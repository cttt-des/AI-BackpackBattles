#include "../runtime/des_snapshot.hpp"
#include "../runtime/kernel_result.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <memory>
#include <stdexcept>
#include <utility>
#include <vector>

namespace {
using namespace static_v1;
using kernel_runner::DesOpeningSnapshot;
using kernel_runner::DesSnapshotCache;
unsigned checks=0, fights=0;
void check(bool value,const char* why) { ++checks; if(!value)throw std::runtime_error(why); }
template<class R> auto need(R result) { check(bool(result),"fixture allocation/operation"); return result.value; }
std::uint64_t bits(double value) { return std::bit_cast<std::uint64_t>(value); }

// Compare named RNG fields, never padding bytes. Include every adapter field,
// including fields unused by the currently selected roll method.
struct RngImage {
    std::vector<std::uint64_t> words;
    void stream(const RngStream& r) {
        words.insert(words.end(),{r.pcg.state,r.pcg.inc,r.current_seed,r.inc,std::uint64_t(r.randomized_flag)});
    }
    void balanced(const BalancedRng& r) {
        words.insert(words.end(),{bits(r.expected_wins),std::uint64_t(r.wins),bits(r.balancedness),
            std::uint64_t(r.last_result),bits(r.extra_luck),bits(r.last_target),bits(r.accumulated_chance)});
    }
    explicit RngImage(const battle::BattleState& s) {
        stream(s.rng.core);stream(s.rng.math);
        for(const auto& c:s.characters) {
            balanced(c.accuracy_rng);balanced(c.crit_rng);balanced(c.crit_resistance_rng);balanced(c.stun_resistance_rng);
        }
        for(std::size_t n=0;n<s.item_count;++n) {
            balanced(s.items[n].chance_rng);words.push_back(bits(s.items[n].damage_range_rng.drift));
        }
    }
};
void same_rng(const battle::BattleState& s,const RngImage& expected,const char* why) {
    check(RngImage(s).words==expected.words,why);
}

struct Side {
    abi::PackedSide packed{};
    std::vector<abi::PackedItem> items;
    std::vector<std::int16_t> cells;
    std::vector<abi::PackedAffectedGroup> groups;
    explicit Side(std::initializer_list<int> ids,bool gems=false) {
        packed.char_class=1;packed.health=170;packed.stamina=5;packed.base_max_stamina=5;
        packed.regen=1;packed.snapshot_stamina=-1;
        unsigned n=0;
        for(int id:ids) {
            abi::PackedItem item{};item.item_id=id;item.crafted=-1;item.n_sockets=0;
            for(auto& gem:item.gems)gem=-1;
            item.occupied_off=item.collision_off=static_cast<std::uint16_t>(n);
            item.n_occupied=item.n_collision=1;
            cells.push_back(static_cast<std::int16_t>(n));cells.push_back(0);
            if(gems && n==0) {
                // One attached and one excess gem exercise construction order.
                item.n_sockets=1;item.n_gems=2;item.gems[0]=94;item.gems[1]=94;
            }
            items.push_back(item);++n;
        }
        // Every color points at the complete actual occupied row. Real ready/
        // placement/prepare predicates still decide which targets are eligible.
        for(auto& item:items) {
            item.affected_group_off=static_cast<std::uint16_t>(groups.size());item.n_affected_groups=4;
            for(int color=0;color<4;++color)
                groups.push_back({color,static_cast<std::uint16_t>(items.size()),0});
        }
        packed.n_items=static_cast<std::int32_t>(items.size());packed.items=items.data();
        packed.cells_xy=cells.data();packed.affected_groups=groups.data();
    }
    Side(const Side&)=delete;
    Side& operator=(const Side&)=delete;
};
struct Lineup {
    Side player,opponent;
    Lineup(std::initializer_list<int> a,std::initializer_list<int> b,bool gems=false):player(a,gems),opponent(b,gems){}
};
abi::BattleOptions options(std::uint64_t seed=42,bool reseed=false) {
    abi::BattleOptions o{};o.seed=seed;o.reseed_after_player_character=reseed;
    o.max_time=8;o.max_ticks=1200;o.custom_health_multiplier=100;o.native_activation_order=1;
    o.label_rng_enabled=1;o.record_per_item=1;return o;
}
struct Workspace {
    std::unique_ptr<battle::BattleState> state=std::make_unique<battle::BattleState>();
    std::unique_ptr<kernel::DesRuntime> host;
    void assemble(Lineup& lineup,const abi::BattleOptions& o,bool training=true) {
        input::SceneView scene;
        check(bool(input::validate_c_api(&lineup.player.packed,&lineup.opponent.packed,&o,
            {kernel::admitted_kinds,catalog::kDefaultSockets},{},scene)),"lineup entrance certification");
        check(bool(battle::begin(scene,*state,training)),"cold begin");
        if(!host)host=std::make_unique<kernel::DesRuntime>(*state,true);else host->reset(true);
        host->reset_generated_scalar_rules(); // execute_host_impl does this before assemble.
        host->visuals.initialize(training,training,training&&!o.label_rng_enabled?3:0);
        host->retain_visual_rng=false;host->frames.native_frame_rng=false;
        const auto assembled=battle::assemble(scene,*state,*host);
        if(!assembled || !host->good())std::fprintf(stderr,"assembly domain=%u code=%u entity=%u\n",
            unsigned(host->failure.domain),host->failure.code,unsigned(host->failure.entity));
        check(bool(assembled)&&host->good(),"generated cold assemble");
    }
    abi::BattleResult fight() {
        host->install(startup::ReplayConfig{});check(host->good(),"install opening");
        const auto out=host->run_des();
        if(!host->good())std::fprintf(stderr,"DES domain=%u code=%u entity=%u stop=%u error=%u\n",
            unsigned(host->failure.domain),host->failure.code,unsigned(host->failure.entity),unsigned(out.stop),unsigned(out.error));
        check(host->good() && out.error==des::Error::None,"generated DES fight succeeds");
        check(out.natural || out.stop==des::Stop::TimedOut || out.stop==des::Stop::MaxTicks,"completed or explicitly capped fight");
        ++fights;return kernel::extract(*host);
    }
};
void grid_limits() {
    Lineup lineup({251,119,135,473},{128,186,245},true);
    Workspace original,scheduled;
    for(int limit=0;limit<3;++limit) {
        auto o=options();
        if(limit==0)o.max_ticks=163;
        if(limit==1)o.max_time=12*frame::delta;
        if(limit==2)o.formal_ev_gate=1;
        original.assemble(lineup,o);
        auto& ref=*original.host;
        ref.install(startup::ReplayConfig{});
        frame::start(ref);
        const auto terminal=frame::run(ref);
        const auto expected=kernel::extract(ref);
        check(ref.good()&&(limit==0?terminal.max_ticks_hit:limit==1?terminal.timed_out:terminal.event_capped),
              "frame reference reaches requested grid budget");
        for(bool full:{false,true}) {
            scheduled.assemble(lineup,o);
            auto& h=*scheduled.host;
            h.install(startup::ReplayConfig{});
            const auto out=h.run_des(full);
            const auto got=kernel::extract(h);
            check(h.good()&&out.error==des::Error::None&&terminal.stop==h.frames.stop&&
                  !std::memcmp(&expected,&got,sizeof(got)),"grid budget stop and 400B parity");
            same_rng(*scheduled.state,RngImage(*original.state),"grid budget RNG parity");
        }
    }
}
void grid_boundaries() {
    grid_limits();
    {
        Lineup hidden({281,251,119,135,473},{128,186,245},true);
        Workspace logged,training;
        const auto run=[&](Workspace& w,bool record) {
            w.assemble(hidden,options());
            auto& host=*w.host;
            host.event.events.record_logged=record;
            const auto result=w.fight();
            check(host.frames.track_hidden_log&&host.hidden_written>0&&
                  host.hidden_written==host.event.events.logged_count,
                  "all rows contribute to hidden replay, including unobserved activations");
            return result;
        };
        const auto a=run(logged,true),b=run(training,false);
        check(!std::memcmp(&a,&b,sizeof(a))&&logged.host->hidden_rows==training.host->hidden_rows,
              "hidden row positions and results independent of public logging");
        same_rng(*training.state,RngImage(*logged.state),"hidden replay RNG parity");
    }
    constexpr double dt=frame::delta;
    Lineup lineup({251},{128},true);
    Workspace fast,ref;
    const auto setup=[&](Workspace& w) {
        w.assemble(lineup,options());
        auto& h=*w.host;auto& s=*w.state;
        s.activated=true;h.frames.fatigue_next=5.0;
        s.characters[0].cur_stamina=0.25;
        s.characters[0].stunned_duration=4*dt;
        const auto owner=s.sides[0].inventory[0],gem=s.item(owner).gems[0];
        check(gem!=no_entity&&!s.item(gem).placed,"attached gem ticks at unit speed");
        h.activate_cooldown(gem);s.item(gem).trigger_time=4*dt;
        auto& timers=h.generated_timers;
        const auto make=[&]() {
            const auto result=timers.new_item_timer(h,owner,62000,rule_timers::no_callback);
            check(bool(result),"create grid timer");return result.id;
        };
        const auto old=make(),live=make();
        check(old!=live&&timers.start(h,old,dt)==rule_timers::Status::ok&&
              timers.start(h,live,8*dt)==rule_timers::Status::ok,"restart removed alias and live replacement");
        timers.state(live)->first_pass=2;
        return std::array{old,live};
    };
    const auto ids=setup(fast);
    check(ids==setup(ref),"same cold timer identities");
    auto& h=*fast.host;auto& s=*fast.state;
    auto& timers=h.generated_timers;
    const auto gem=s.item(s.sides[0].inventory[0]).gems[0];
    kernel::DesRuntime::GridSources sources;
    h.grid_refresh(sources);
    const auto tick=[](Workspace& w) {
        frame::physics_tick(*w.host);
        w.state->tick_count=++w.host->frames.driver_ticks;
        check(w.host->good(),"real boundary tick");
    };
    h.grid_advance(sources,12);
    check(s.tick_count==0&&timers.state(ids[1])->left==8*dt,"future first_pass forces original frame");
    tick(fast);tick(ref);
    check(timers.state(ids[1])->left==8*dt,"ineligible timer untouched by first pass");
    h.grid_advance(sources,12);
    tick(ref);tick(ref);
    check(s.tick_count==3&&s.characters[0].stunned_duration==dt&&s.item(gem).trigger_time==4*dt,
          "stop before stun expires without ticking gem");
    check(timers.state(ids[0])->left==dt&&timers.state(ids[1])->left==6*dt,
          "tick live replacement only, ignoring restarted alias");
    tick(fast);tick(ref);
    check(s.characters[0].stunned_duration==0&&s.item(gem).trigger_time==3*dt,
          "gem advances on the stun expiry frame");
    h.grid_advance(sources,12);
    tick(ref);tick(ref);
    check(s.tick_count==6&&s.item(gem).trigger_time==dt,"cooldown equality is a real boundary");
    check(s.frame_counter==ref.state->frame_counter&&s.timer_pass_epoch==ref.state->timer_pass_epoch&&
          bits(s.time)==bits(ref.state->time)&&bits(s.combat_time)==bits(ref.state->combat_time)&&
          bits(s.characters[0].cur_stamina)==bits(ref.state->characters[0].cur_stamina)&&
          bits(h.frames.fatigue_next)==bits(ref.host->frames.fatigue_next),"passive prefix matches real ticks");
    same_rng(s,RngImage(*ref.state),"passive prefix stream parity");
    h.deactivate_cooldown(gem);h.grid_refresh(sources);
    h.grid_advance(sources,12);
    check(s.tick_count==9&&timers.state(ids[1])->left==0&&timers.state(ids[1])->fire_count==0,
          "timer equality is passive");
    tick(fast);
    check(timers.state(ids[1])->fire_count==1&&timers.state(ids[0])->fire_count==0,
          "strict negative timeout fires only the live timer");
}
void clean_opening(const Workspace& w,const abi::BattleOptions& o) {
    const auto& s=*w.state;const auto& h=*w.host;
    check(s.phase==battle::Phase::AfterAssembly&&s.schema_version==1,"restored assembly phase/schema");
    check(s.item_count==s.items.size(),"exact constructed item prefix");
    check(s.time==0&&s.combat_time==0&&s.frame_counter==0&&s.fatigue_counter==0,"restored battle clocks");
    check(bits(s.max_time)==bits(o.max_time>0?o.max_time:180.0),"new options max_time fallback");
    check(h.good()&&h.failure.domain==kernel::Domain::none&&!h.retain_visual_rng&&!h.observer_hook,"cleared failure/visual policy");
    check(h.event.events.count==0&&h.event.events.logged_count==0&&h.event.pending.empty()&&h.event.error==events::Error::none,"cleared events");
    check(!h.des_scheduler&&h.des_startup_count==0&&h.des_clock==0&&h.des_item_orders.empty(),"cleared DES scheduler state");
    check(!h.frames.native_frame_rng&&h.frames.driver_ticks==0&&h.startup_storage.phase==startup::Phase::Empty,"cleared frames/startup");
    check(h.card_deferred_starts.size()==0&&h.rule_blinding_idle_pending_mask==0,"cleared deferred starts/idle calls");
    check(h.score.damage[0]==0&&h.score.damage[1]==0&&h.score.out_of_stamina==0,"cleared score");
}
void parity_sequence(Workspace& reused,Lineup& lineup,bool training) {
    auto initial=options();reused.assemble(lineup,initial,training);
    DesOpeningSnapshot snap;check(snap.capture(*reused.state,*reused.host),"capture post-assembly");
    check(snap.matches(*reused.state,*reused.host,&lineup.player.packed,&lineup.opponent.packed),"same instance and keys match");
    if(std::memcmp(&lineup.player.packed,&lineup.opponent.packed,sizeof(abi::PackedSide))!=0)
        check(!snap.matches(&lineup.opponent.packed,&lineup.player.packed),"swapped side keys rejected");
    bool seed_dependent=false;
    for(std::size_t i=0;i<reused.state->item_count;++i)
        seed_dependent=seed_dependent || reused.state->meta(reused.state->items[i].id).script==
            catalog::ScriptKind::gd_core_items_Exclusive_MagicRing;
    auto captured_options=initial;
    const std::array<std::uint64_t,8> seeds{42,42,0,0xffffffffffffffffULL,20261208,42,0,0x8000000000000000ULL};
    for(std::size_t n=0;n<seeds.size();++n) {
        auto o=options(seeds[n],n>=3 && n!=6);
        if(n==2)o.max_time=0;
        if(n==3){o.has_rng_state=1;o.rng_state=0x123456789abcdef0ULL;o.max_time=2;}
        if(n==4){o.below_master=1;o.round_id=17;o.custom_health_multiplier=115;o.label_rng_enabled=0;}
        if(n==5){o.native_activation_order=0;o.record_per_item=0;o.max_time=0.5;}
        Workspace cold;cold.assemble(lineup,o,training);const RngImage opening(*cold.state);
        const auto old_epoch=reused.state->descriptor_epoch;
        check(snap.restore(*reused.state,*reused.host,o),"sequential in-place restore");
        const bool rebuilt=seed_dependent && (o.seed!=captured_options.seed ||
            o.reseed_after_player_character!=captured_options.reseed_after_player_character);
        check(reused.state->descriptor_epoch==old_epoch+(rebuilt?1:0),
            "only seed-dependent rule assembly uses a cold lifecycle");
        if(rebuilt)captured_options=o;
        clean_opening(reused,o);same_rng(*reused.state,opening,"post-assembly stream and all adapter parity");
        const auto expected=cold.fight();const RngImage final_rng(*cold.state);
        const auto actual=reused.fight();
        check(std::memcmp(&expected,&actual,sizeof(actual))==0,"all 400 BattleResult bytes match cold fight");
        same_rng(*reused.state,final_rng,"post-fight streams and all adapters match cold fight");
    }
    Workspace other;other.assemble(lineup,initial,training);
    check(!snap.restore(*other.state,*other.host,initial),"cross-instance restore rejected");
    check(!snap.restore(*reused.state,*other.host,initial),"cross-runtime restore rejected");
    if(std::memcmp(&lineup.player.packed,&lineup.opponent.packed,sizeof(abi::PackedSide))!=0)
        check(!snap.restore(*reused.state,*reused.host,initial,&lineup.opponent.packed,&lineup.player.packed),"wrong explicit keys rejected");
    check(snap.restore(*reused.state,*reused.host,initial),"negative attempts retain valid snapshot");
    check(snap.restore(*reused.state,*reused.host,reused.state->options),"options may alias the destination options");
    reused.host->event.events.create(0,1,events::Origin::none());
    DesOpeningSnapshot emitted;check(!emitted.capture(*reused.state,*reused.host),"opening with allocated event cannot be captured");
    check(snap.restore(*reused.state,*reused.host,initial),"failed separate capture leaves original image usable");
    reused.host->install(startup::ReplayConfig{});
    DesOpeningSnapshot installed;check(!installed.capture(*reused.state,*reused.host),"installed replay cannot be captured as opening");
    check(snap.restore(*reused.state,*reused.host,initial),"opening can reset an installed workspace");
    reused.assemble(lineup,initial,training);
    check(!snap.restore(*reused.state,*reused.host,initial),"cold begin/reset invalidates old snapshot even with same keys");
    check(snap.capture(*reused.state,*reused.host),"recapture same runtime after new assembly");
    check(snap.restore(*reused.state,*reused.host,initial),"recaptured image restores");
    snap.clear();check(!snap.matches(&lineup.player.packed,&lineup.opponent.packed),"clear invalidates keys");
}

void replace_lineup() {
    Lineup first({119},{128}),second({469,273,380},{495,376});
    Workspace reused,cold;auto o=options(20261208,true);DesOpeningSnapshot snap;
    reused.assemble(first,o);check(snap.capture(*reused.state,*reused.host),"capture first lineup for replacement");
    reused.assemble(second,o);
    check(!snap.matches(*reused.state,*reused.host,&first.player.packed,&first.opponent.packed),"different assembly expires first lineup");
    check(snap.capture(*reused.state,*reused.host),"replace same snapshot with second lineup");
    check(!snap.matches(&first.player.packed,&first.opponent.packed),"replacement no longer accepts original side keys");
    DesOpeningSnapshot moved=std::move(snap);
    check(!snap.matches(&second.player.packed,&second.opponent.packed),"moved-from snapshot is empty");
    cold.assemble(second,o);const RngImage opening(*cold.state);
    check(moved.restore(*reused.state,*reused.host,o),"moved replacement snapshot restores same runtime");
    same_rng(*reused.state,opening,"second-lineup opening RNG parity");
    const auto expected=cold.fight(),actual=reused.fight();
    check(std::memcmp(&expected,&actual,sizeof(actual))==0,"replacement second-lineup 400B parity");
    same_rng(*reused.state,RngImage(*cold.state),"replacement second-lineup final RNG parity");
}

void compare_cold_fight(Workspace& cold,Workspace& reused) {
    same_rng(*reused.state,RngImage(*cold.state),"cached opening RNG");
    const auto expected=cold.fight(),actual=reused.fight();
    for(unsigned side=0;side<2;++side) {
        const auto& a=cold.state->sides[side].ordered;
        const auto& b=reused.state->sides[side].ordered;
        check(a.count==b.count,"cached activation length");
        for(std::size_t i=0;i<a.count;++i)check(a[i]==b[i],"cached activation order differs from cold");
    }
    check(std::memcmp(&expected,&actual,sizeof(actual))==0,"cached result differs from cold 400B result");
    same_rng(*reused.state,RngImage(*cold.state),"cached final RNG");
    const auto& a=cold.host->event.events;
    const auto& b=reused.host->event.events;
    check(a.count==b.count&&a.logged_count==b.logged_count&&a.logged==b.logged,"cached event sequence");
    for(std::size_t i=0;i<a.count;++i) {
        const auto& x=a.values[i];const auto& y=b.values[i];
        check(bits(x.timestamp)==bits(y.timestamp)&&x.id==y.id&&x.parent==y.parent&&
              x.type==y.type&&x.target==y.target&&x.origin.kind==y.origin.kind&&
              x.origin.entity==y.origin.entity&&x.origin.stack==y.origin.stack&&x.params==y.params&&
              x.integer==y.integer&&bits(x.real)==bits(y.real)&&x.was_reflected==y.was_reflected&&
              x.was_used==y.was_used&&x.was_protected==y.was_protected&&x.was_resisted==y.was_resisted&&
              x.parameter_item==y.parameter_item,"cached event payload differs from cold");
    }
}

void cache_views() {
    // Keep the first backing alive and valid, but change its contents AFTER
    // its borrow ends. The second call uses the original values at new addresses.
    Lineup old({516,68},{68,516}),next({516,68},{68,516});
    std::int32_t original[]{0,1},current[]{0,1};
    for(auto* side:{&old.player,&old.opponent}) {
        side->packed.n_activation_order=2;side->packed.activation_order=original;
    }
    for(auto* side:{&next.player,&next.opponent}) {
        side->packed.n_activation_order=2;side->packed.activation_order=current;
    }
    Workspace reused,cold;DesSnapshotCache cache;const auto o=options();
    reused.assemble(old,o);
    check(cache.capture(*reused.state,*reused.host,&old.player.packed,&old.opponent.packed),"capture old backing");
    reused.fight();
    std::swap(original[0],original[1]);
    check(!cache.matches(&old.player.packed,&old.opponent.packed),"reject in-place activation order change");
    for(auto* lineup:{&next,&old}) {
        if(lineup==&old)std::swap(original[0],original[1]);
        const auto* player=&lineup->player.packed;
        const auto* opponent=&lineup->opponent.packed;
        check(cache.matches(player,opponent),"value match independent of backing address");
        cold.assemble(*lineup,o);
        check(cache.restore(*reused.state,*reused.host,o,player,opponent),"restore equal contents");
        compare_cold_fight(cold,reused);
        for(unsigned side=0;side<2;++side) {
            const auto& view=reused.state->sides[side].input;
            const auto* source=side?opponent:player;
            check(view.source==source&&view.items.data()==source->items&&view.cells_xy==source->cells_xy&&
                  view.affected_groups==source->affected_groups&&view.activation_order.data()==source->activation_order,
                  "all SideView borrows must belong to this call");
        }
    }
    next.player.cells[0]+=1;
    check(!cache.matches(&next.player.packed,&next.opponent.packed),"reject mutated cells");
    next.player.cells[0]-=1;
    next.opponent.groups[0].color+=1;
    check(!cache.matches(&next.player.packed,&next.opponent.packed),"reject mutated groups");
    next.opponent.groups[0].color-=1;
    next.player.items[0].rotation=90;
    check(!cache.matches(&next.player.packed,&next.opponent.packed),"reject mutated items");
}

void cache_metrics() {
    Lineup lineup({516,68},{68,516});
    const auto* a=&lineup.player.packed;const auto* b=&lineup.opponent.packed;
    Workspace reused,cold;DesSnapshotCache cache;
    auto o=options();o.record_per_item=0;
    reused.assemble(lineup,o);
    check(cache.capture(*reused.state,*reused.host,a,b),"capture without metrics");
    reused.fight();
    for(unsigned n=0;n<4;++n) {
        o.record_per_item=(n%2==0);
        o.label_rng_enabled=n<2;
        o.reseed_after_player_character=n>=2;
        o.has_rng_state=n>=2;o.rng_state=n>=2?0x123456789abcdef0ULL:0;
        cold.assemble(lineup,o);
        check(cache.restore(*reused.state,*reused.host,o,a,b),"cache hit after options change");
        if(o.record_per_item)
            check(reused.state->items[0].item_metrics[4]==0,"stale activation count on re-enabling metrics");
        compare_cold_fight(cold,reused);
        if(o.record_per_item)
            check(reused.state->items[0].item_metrics[4]>0,"fixture must exercise recorded activation");
    }
}

void cache_eviction() {
    Lineup lineup({516,68},{68,516});
    auto* a=&lineup.player.packed;const auto* b=&lineup.opponent.packed;
    Workspace reused,cold;DesSnapshotCache cache;const auto o=options();
    static_assert(DesSnapshotCache::kCapacity==16);
    for(int i=0;i<=16;++i) {
        a->snapshot_stamina=i*0.25;
        check(!cache.matches(a,b),"new stamina snapshot must miss");
        reused.assemble(lineup,o);
        check(cache.capture(*reused.state,*reused.host,a,b),"capture stamina key");
        if(i==15) {
            a->snapshot_stamina=0;
            check(cache.restore(*reused.state,*reused.host,o,a,b),"touch first of sixteen entries");
            cold.assemble(lineup,o);compare_cold_fight(cold,reused);
        }
    }
    a->snapshot_stamina=0.25;
    check(!cache.matches(a,b),"seventeenth entry evicts least recently restored key");
    a->snapshot_stamina=0;
    check(cache.restore(*reused.state,*reused.host,o,a,b),"recently touched key survives eviction");
    cold.assemble(lineup,o);compare_cold_fight(cold,reused);
}

void cache_lookup_lifetime() {
    using kernel_runner::des_snapshot_detail::Lookup;
    Lineup lineup({273,251,119},{186,245});
    auto* a=&lineup.player.packed;auto* b=&lineup.opponent.packed;
    Workspace reused,cold;DesSnapshotCache cache;
    const auto o=options(42);
    reused.assemble(lineup,o);
    auto& s=*reused.state;auto& h=*reused.host;
    Lookup hit;
    check(cache.capture(s,h,a,b)&&cache.probe(a,b,hit),"verified pair");
    check(!cache.restore(s,h,o,b,a,&hit),"lookup belongs to this ordered pair");
    check(cache.capture(s,h,a,b)&&!cache.restore(s,h,o,a,b,&hit),"old generation rejected");
    check(cache.probe(a,b,hit)&&cache.restore(s,h,o,a,b,&hit,true),"same seed can reuse");
    check(!cache.restore(s,h,o,a,b,&hit),"restore advances slot stamp");
    cold.assemble(lineup,o);compare_cold_fight(cold,reused);
    const auto ticks=s.tick_count;
    const RngImage terminal(s);
    for(auto changed:{options(43),options(42,true)}) {
        Lookup next;
        check(cache.probe(a,b,next)&&!cache.restore(s,h,changed,a,b,&next,true),
              "seed-dependent assembly bypasses image restoration");
        check(s.tick_count==ticks,"rejected probe preserves previous battle");
        same_rng(s,terminal,"rejected probe preserves both streams and adapters");
    }
    check(cache.probe(a,b,hit)&&cache.restore(s,h,o,a,b,&hit,true),"bypass retains original entry");
    cold.assemble(lineup,o);compare_cold_fight(cold,reused);
}

void cache_extent() {
    using namespace kernel_runner::des_snapshot_detail;
    // No reads from absent backing, even with large dead offsets.
    abi::PackedItem items[2]{};abi::PackedSide side{};SideExtent ext{};
    side.items=items;side.n_items=2;
    items[0].occupied_off=items[0].collision_off=items[0].affected_group_off=65535;
    items[1].storage=1;items[1].n_occupied=items[1].n_affected_groups=1;
    check(compute_side_extent(side,ext)&&ext.cell_pairs==0&&ext.affected_groups==0,"dead geometry must not require backing");
    abi::PackedAffectedGroup groups[]{{0,0,65535},{1,1,65535},{2,0,0}};
    side.affected_groups=groups;items[0].n_affected_groups=1;items[0].affected_group_off=0;
    check(compute_side_extent(side,ext)&&ext.cell_pairs==0&&ext.affected_groups==1,"empty group offset must not require cells");
    items[0].affected_group_off=2;
    // A sparse prefix may decline caching. The unused middle group's offset
    // must never be interpreted as a requirement for a coordinate buffer.
    const bool cacheable=compute_side_extent(side,ext);
    check(!cacheable||(ext.cell_pairs==0&&ext.affected_groups==3),"irrelevant group cannot enlarge backing");
}

void artificial_storage_and_transients() {
    // A separate synthetic AfterAssembly image exercises nonempty stores that
    // may otherwise be first materialized only during combat. It is deliberately
    // not used as the cold-battle reference above.
    Lineup lineup({469,380,273},{119});Workspace w;auto o=options();w.assemble(lineup,o);
    auto& s=*w.state;auto& h=*w.host;
    const EntityId values[]{2,3,2};const I64 integers[]{-7,0,9223372036854775807LL};
    auto array=need(h.generated_item_arrays.make(values));auto ints=need(h.generated_int_arrays.make(integers));
    auto chess=need(h.generated_chess_cells.make_empty());
    check(arrays::append(chess,chess_cells::CellChoice{})==arrays::Status::ok,"chess array populated");
    auto item_dict=need(h.generated_item_dicts.make_empty());
    auto float_dict=need(h.generated_float_dicts.make_empty());
    auto index_dict=need(h.generated_item_index_dicts.make_empty());
    auto bool_dict=need(h.generated_item_bool_dicts.make_empty());
    auto rope_dict=need(h.generated_rope_float_dicts.make_empty());
    check(dicts::set(item_dict,EntityId{2},EntityId{3})==dicts::Status::ok,"item dictionary populated");
    check(dicts::set(float_dict,I64{-9},-0.0)==dicts::Status::ok,"float dictionary signed zero populated");
    check(dicts::set(index_dict,EntityId{2},I64{-99})==dicts::Status::ok,"index dictionary populated");
    check(dicts::set(bool_dict,no_entity,true)==dicts::Status::ok,"bool dictionary Null key populated");
    check(dicts::set(rope_dict,EntityId{3},0.125)==dicts::Status::ok,"rope dictionary populated");
    h.context_cube_advanced=item_dict;h.context_rope_speedups=rope_dict;
    auto descriptors=need(h.generated_descriptor_collections.make_array());
    auto set=need(h.generated_descriptor_collections.make_set());
    check(h.generated_descriptor_collections.append(descriptors,DescriptorRef{5,true})==descriptor_collections::Status::ok,"descriptor array populated");
    check(h.generated_descriptor_collections.append(set,DescriptorRef{519,false})==descriptor_collections::Status::ok,"descriptor set populated");
    check(bool(h.generated_dynamic_types.add(0,I64{22},EntityId{2})),"dynamic grant populated");
    check(bool(h.generated_dynamic_types.add(0,I64{22},EntityId{2})),"duplicate dynamic grant populated");
    const auto* dynamic_identity=h.generated_dynamic_types.observe(0).storage_identity();
    const auto charge=h.generated_charge_storage.make();charge.value->inventory_cells={{1,2},{3,4}};
    charge.value->callback_delays={0.25,0.5};charge.value->elapsed=0.125;charge.value->cur_charged_item=2;
    auto effect=need(h.generated_ring_effect_records.make());
    check(h.generated_ring_effect_records.set_stack(effect,I64{105})==ring_effects::Status::ok,"ring record populated");
    auto ring_array=need(h.generated_ring_effect_arrays.make_empty());
    check(ring_effects::append(ring_array,effect)==ring_effects::Status::ok,"ring array populated");
    auto ring_map=need(h.generated_ring_effect_maps.make_empty());
    check(ring_effects::map_set(ring_map,I64{2},ring_array)==ring_effects::Status::ok,"ring map populated");
    check(bool(h.generated_bag_arrays.prepare_inside(0,[&]{return arrays::Result<arrays::ItemArray>{arrays::Status::ok,array};})),"bag cache populated");
    check(h.generated_affected_arrays.publish(0,2,{arrays::Status::ok,array})==arrays::Status::ok,"affected cache populated");
    const auto timer=h.generated_timers.new_item_timer(h,2,rule_timers::NameKey{65534},rule_timers::no_callback,true);
    check(bool(timer),"synthetic MultiTimer created");
    check(h.generated_timers.start(h,timer.id,0.25)==rule_timers::Status::ok,"timer countdown populated");
    check(h.generated_timers.start(h,timer.id,0.5)==rule_timers::Status::ok,"timer pending timestamp populated");
    auto* timer_identity=h.generated_timers.state(timer.id);
    check(h.thor_effect_sources.begin_battle(2),"synthetic Thor reservation");
    const auto thor=h.thor_effect_sources.create(2);check(thor!=thor_sources::null,"synthetic Thor Source");
    h.thor_effect_sources.assume_valid(thor).min_damage=123;
    auto* thor_identity=&h.thor_effect_sources.assume_valid(thor);
    h.generated_sandbag_active=true;
    check(h.event.bus.connect(0,SignalKey{0},2,MethodId{0}),"synthetic assembly listener");
    const auto listeners=h.event.bus.impl.listener_count(0,SignalKey{0});
    DesOpeningSnapshot snap;check(snap.capture(s,h),"capture nonempty synthetic stores");
    const auto array_count=h.generated_item_arrays.active_arrays();
    const auto dict_count=h.generated_item_dicts.active_dicts();
    const auto dynamic_count=h.generated_dynamic_types.materialized_owners();
    auto tail=need(h.generated_item_arrays.make_empty());check(arrays::append(tail,EntityId{9})==arrays::Status::ok,"combat-only array tail");
    auto tail_dict=need(h.generated_item_dicts.make_empty());check(dicts::set(tail_dict,EntityId{9},EntityId{8})==dicts::Status::ok,"combat-only dictionary tail");
    auto tail_charge=h.generated_charge_storage.make();tail_charge.value->callback_delays={8};
    arrays::clear(array);arrays::clear(ints);arrays::clear(chess);
    arrays::clear(descriptor_collections::detail::Access::storage(descriptors));
    arrays::clear(descriptor_collections::detail::Access::storage(set));
    dicts::set(item_dict,EntityId{2},EntityId{4});dicts::set(float_dict,I64{-9},5.0);
    dicts::set(index_dict,EntityId{2},I64{1});dicts::set(bool_dict,no_entity,false);dicts::set(rope_dict,EntityId{3},9.0);
    h.generated_dynamic_types.clear(0);h.generated_dynamic_types.add(1,I64{99},EntityId{3});
    charge.value->inventory_cells.clear();charge.value->callback_delays.clear();charge.value->elapsed=99;
    h.generated_ring_effect_records.set_stack(effect,I64{0});ring_effects::clear(ring_map);ring_effects::clear(ring_array);
    h.generated_bag_arrays.reset(s.item_count);h.generated_affected_arrays.reset(s.item_count);
    h.generated_timers.stop(h,timer.id);h.thor_effect_sources.assume_valid(thor).min_damage=0;
    h.event.bus.disconnect_all();h.event.events.create(9,1,events::Origin::none());h.event.error=events::Error::queue_capacity;
    h.event.pending.push_back({});
    h.card_deferred_starts.enqueue(2);h.rule_queue_blinding_idle(0);h.generated_sandbag_active=false;
    h.score.damage[0]=12;h.frames.native_frame_rng=true;h.des_clock=8;h.des_startup_count=1;h.des_item_orders={9};
    h.failure.domain=kernel::Domain::rule;h.retain_visual_rng=true;h.in_timer=h.pending_end=true;
    h.hidden_rows={1};h.hidden_log_pending=true;h.replay_host_next=5;h.replay_host_invalid=true;
    s.time=10;s.combat_time=7;s.frame_counter=99;s.fatigue_counter=9;s.characters[0].cur_health=-100;
    check(snap.restore(s,h,o),"restore synthetic stores/transient pollution");clean_opening(w,o);
    check(array.node->length==3&&array.node->slots[0]==2&&array.node->slots[1]==3,"same ItemArray header and ordered prefix");
    check(ints.node->length==3&&ints.node->slots[2]==integers[2]&&chess.node->length==1,"int/chess headers restored");
    check(h.generated_item_arrays.active_arrays()==array_count&&tail.node->length==0,"actual array count and cleared combat tail");
    check(h.generated_item_dicts.active_dicts()==dict_count&&tail_dict.node->length==0,"actual dictionary count and cleared combat tail");
    check(dicts::lookup(item_dict,EntityId{2}).value==3&&bits(dicts::lookup(float_dict,I64{-9}).value)==bits(-0.0),"item/float dictionary contents restored");
    check(dicts::lookup(index_dict,EntityId{2}).value==-99&&dicts::lookup(bool_dict,no_entity).value&&dicts::lookup(rope_dict,EntityId{3}).value==0.125,"index/bool/rope dictionaries restored");
    check(h.context_cube_advanced.same_storage(item_dict)&&h.context_rope_speedups.same_storage(rope_dict),"Context handles retain header identity");
    check(descriptor_collections::has(descriptors,DescriptorRef{5,true}).value&&descriptor_collections::has(set,DescriptorRef{519,false}).value,"descriptor array/set contents retained");
    check(h.generated_dynamic_types.materialized_owners()==dynamic_count&&h.generated_dynamic_types.observe(0).storage_identity()==dynamic_identity&&h.generated_dynamic_types.observe(0).grants(0).size()==2,"dynamic owner address and duplicate grants restored");
    check(!h.generated_dynamic_types.has_type(1,I64{99}),"combat dynamic owner removed");
    check(charge.value->inventory_cells.size()==2&&charge.value->callback_delays.size()==2&&charge.value->elapsed==0.125&&charge.value->cur_charged_item==2,"ChargeRef state restored in same Node");
    check(!tail_charge.value->active&&tail_charge.value->callback_delays.empty(),"combat charge tail reset");
    check(h.generated_ring_effect_records.stack(effect).value==105&&ring_effects::map_get(ring_map,I64{2}).value.same_storage(ring_array)&&ring_array.node->length==1,"ring index/array/map restored");
    check(h.generated_bag_arrays.inside(0).same_storage(array)&&h.generated_affected_arrays.value(0,2).same_storage(array)&&h.generated_affected_arrays.mask(0)==4,"bag/affected caches retain canonical shared header");
    check(h.generated_timers.state(timer.id)==timer_identity&&!timer_identity->stopped&&timer_identity->pending()==1&&timer_identity->left==0.25,"MultiTimer address/countdown/pending entries restored");
    check(&h.thor_effect_sources.assume_valid(thor)==thor_identity&&thor_identity->min_damage==123,"Thor Source backing restored in-place");
    check(h.generated_sandbag_active&&h.event.bus.impl.listener_count(0,SignalKey{0})==listeners,"assembly sandbag/listeners restored");
    check(!h.in_timer&&!h.pending_end&&h.hidden_rows.empty()&&!h.hidden_log_pending&&h.replay_host_next==0&&!h.replay_host_invalid,"remaining transient flags reset");
    check(s.characters[0].cur_health==170,"character values restored");
    check(snap.restore(s,h,o),"repeat synthetic restore is idempotent");
}

void recapture_storage_and_value_keys() {
    Lineup empty({},{});Workspace w;const auto o=options();w.assemble(empty,o);
    auto& s=*w.state;auto& h=*w.host;
    // Pool sizes are captured independently of the generated dispatch metadata.
    auto& pool=h.scalar_storage.pool_0;
    check(h.scalar_storage.active_layouts.empty()&&h.scalar_storage.counts[0]==0,
        "empty lineup has no scalar dispatch metadata");
    check(pool.reset(1),"independently populated scalar pool");
    std::memset(static_cast<void*>(pool.data()),0xa5,sizeof(pool[0]));
    std::vector<unsigned char> scalar_bytes(sizeof(pool[0]));
    std::memcpy(scalar_bytes.data(),pool.data(),scalar_bytes.size());
    auto array=need(h.generated_item_arrays.make_empty());
    check(arrays::append(array,EntityId{2})==arrays::Status::ok,"recapture array populated");
    DesOpeningSnapshot snap;check(snap.capture(s,h),"capture independent scalar pool");
    check(pool.reset(2),"pollute scalar pool size");
    std::memset(static_cast<void*>(pool.data()),0x5a,2*sizeof(pool[0]));arrays::clear(array);
    check(snap.restore(s,h,o),"restore independent scalar pool");
    check(pool.size()==1&&std::memcmp(pool.data(),scalar_bytes.data(),scalar_bytes.size())==0,
        "scalar object bytes including padding restored");
    check(h.scalar_storage.active_layouts.empty()&&h.scalar_storage.counts[0]==0,
        "scalar dispatch metadata restored independently");
    check(array.node->length==1&&array.node->slots[0]==2,"populated image array restored");

    abi::PackedSide player{},opponent{};
    std::memcpy(&player,&empty.player.packed,sizeof(player));
    std::memcpy(&opponent,&empty.opponent.packed,sizeof(opponent));
    check(snap.matches(s,h,&player,&opponent),"equal PackedSide value keys at different addresses match");
    player.health+=1;
    check(!snap.matches(&player,&opponent),"different PackedSide value key rejected");
    player.health-=1;
    check(snap.restore(s,h,o,&player,&opponent),"restore with equal PackedSide value keys");
    check(s.sides[0].input.source==&player&&s.sides[1].input.source==&opponent,
        "restore rebinds borrowed source pointers to explicit value keys");

    // Replace the same image with an empty assembly, retaining allocated nodes.
    pool.clear(); // This deliberately unregistered pool is outside reset's layout list.
    w.assemble(empty,o);check(snap.capture(s,h),"replace populated image with empty image");
    check(pool.reset(1),"post-empty-capture scalar tail");
    auto tail=need(h.generated_item_arrays.make_empty());
    check(arrays::append(tail,EntityId{9})==arrays::Status::ok,"post-empty-capture array tail");
    const auto empty_dicts=h.generated_item_dicts.active_dicts();
    auto dict=need(h.generated_item_dicts.make_empty());
    check(dicts::set(dict,EntityId{9},EntityId{8})==dicts::Status::ok,"post-empty-capture dictionary tail");
    const auto charge=h.generated_charge_storage.make();
    check(charge.value!=nullptr,"post-empty-capture charge tail");charge.value->callback_delays={9};
    for(unsigned repeat=0;repeat<2;++repeat) {
        check(snap.restore(s,h,o),"repeat restore of replacement empty image");
        check(pool.size()==0&&h.generated_item_arrays.active_arrays()==0&&tail.node->length==0,
            "empty image clears scalar and array active tails");
        check(h.generated_item_dicts.active_dicts()==empty_dicts&&dict.node->length==0&&
            !charge.value->active&&charge.value->callback_delays.empty(),
            "empty image clears dictionary and charge tails");
    }
}
} // namespace

int main(int argc,char** argv) {
    static_assert(sizeof(abi::BattleResult)==400);
    try {
        if(argc==2) {
            if(!std::strcmp(argv[1],"views"))cache_views();
            else if(!std::strcmp(argv[1],"metrics"))cache_metrics();
            else if(!std::strcmp(argv[1],"eviction"))cache_eviction();
            else if(!std::strcmp(argv[1],"lookup"))cache_lookup_lifetime();
            else if(!std::strcmp(argv[1],"extent"))cache_extent();
            else if(!std::strcmp(argv[1],"grid"))grid_boundaries();
            else throw std::runtime_error("unknown snapshot fixture");
            std::printf("{\"passed\":true,\"checks\":%u,\"fights\":%u,\"scope\":\"%s\"}\n",checks,fights,argv[1]);
            return 0;
        }
        cache_views();cache_metrics();cache_eviction();cache_lookup_lifetime();cache_extent();grid_boundaries();
        Workspace reused;
        Lineup empty({},{});parity_sequence(reused,empty,true);
        Lineup anchored({251,119,135,473},{128,186,245},true);parity_sequence(reused,anchored,false);
        Lineup rich({469,376,39,380,273,459,129,0,30,495},{96,84,233,259,385,218,432,119});
        parity_sequence(reused,rich,true);
        replace_lineup();
        artificial_storage_and_transients();
        recapture_storage_and_value_keys();
        std::printf("{\"passed\":true,\"checks\":%u,\"fights\":%u,\"result_bytes\":400,\"scope\":\"in-place DES opening snapshot;generated cold/restore parity and directed storage\"}\n",checks,fights);
        return 0;
    } catch(const std::exception& error) {
        std::fprintf(stderr,"des_snapshot check %u failed: %s\n",checks,error.what());
        std::printf("{\"passed\":false,\"checks\":%u,\"fights\":%u,\"failure\":\"%s\"}\n",checks,fights,error.what());return 1;
    }
}
