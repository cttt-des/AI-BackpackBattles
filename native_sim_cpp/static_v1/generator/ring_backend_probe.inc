// Extracted verbatim from actual core_runtime.hpp; component only.
inline bool select_rule_backend(const input::SceneView& scene,bool& generated_backend) {
    bool all_generated=true,all_anchor=true;
    for(const auto& side:scene.sides)for(const auto& item:side.items) {
        if(item.storage)continue;
        // Only MagicRing consumes the two cold packed-effect lists. Its typed
        // finite record/key domain is checked once before any construction.
        // Unknown methods on other kinds preserve their original no-op path.
        const bool effect_consumer=catalog::kItems[std::size_t(item.item_id)].script==
            catalog::ScriptKind::gd_core_items_Exclusive_MagicRing;
        bool effects_valid=true;
        if(effect_consumer)for(std::size_t n=0;n<std::size_t(item.n_effects)+item.n_placement_effects;++n) {
            const auto effect=item.effects[n];
            effects_valid=effects_valid&&effect.trigger_type>=0&&effect.trigger_type<=3&&
                effect.stack_type>=101&&effect.stack_type<=110;
        }
        all_generated=all_generated&&generated::body_closed[std::size_t(item.item_id)]&&effects_valid;
        all_anchor=all_anchor&&item_rules::known(static_cast<Kind>(item.item_id));
        for(std::size_t g=0;g<item.n_gems;++g)if(item.gems[g]>=0) {
            // Attached and excess-slot gems are both constructed/readied.
            // They require the same leaf closure as tops,even when an excess
            // slot prevents attachment and any later combat traversal.
            all_generated=all_generated&&generated::body_closed[std::size_t(item.gems[g])];
            // A placed Gem can itself be a socket host in the public packed
            // format. Its child can observe a nullable character through that
            // host; the common prepare chain for this shape is not closed yet.
            // Excess slots still construct/ready and are intentionally allowed.
            const auto sockets=item.n_sockets>=0?item.n_sockets:
                catalog::kItems[std::size_t(item.item_id)].sockets;
            if(catalog::kItems[std::size_t(item.item_id)].is_gem&&g<std::size_t(sockets))
                all_generated=false;
            all_anchor=all_anchor&&item.gems[g]==static_cast<int>(Kind::Sapphire);
        }
    }
    generated_backend=all_generated;
    return all_generated||all_anchor;
}
