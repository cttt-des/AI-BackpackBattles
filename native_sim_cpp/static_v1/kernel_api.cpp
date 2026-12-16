// Strict-A entrance: whole-scene legacy19 or generated-body admission is owned
// by kernel::select_rule_backend. This is not Wave acceptance or a release DLL.
// Fixed registration data: backpack_native/gd_core_runtime.json, raw SHA below.
// Public registration authenticates only fields carried by that ABI. The caller
// binds unregistered JSON/geometry provenance using the exported expected SHA.
#include "runtime/host_runner_types.hpp"
#include "runtime/core_runtime.hpp"
#include "runtime/input_view.hpp"
#include "runtime/des_cache_key.hpp"
#include "runtime/worker_limits.hpp"
#include "runtime/des_snapshot.hpp"
#include "runtime/compact_events.hpp"
#include "runtime/observation.hpp"
#include "runtime/assembly_observation.hpp"
#include "runtime/replay_input.hpp"
#ifndef STATIC_V1_EXTERN_TEMPLATES
#include "runtime/host_runner.hpp"
#else
namespace static_v1::observation { thread_local State state; }
namespace static_v1::assembly::candidate { thread_local State state; }
#endif
#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <cmath>
#include <condition_variable>
#include <cstdint>
#include <cstring>
#include <memory>
#include <mutex>
#include <new>
#include <string>
#include <string_view>
#include <thread>
#include <utility>
#include <vector>
#include <xmmintrin.h>
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>

#if defined(_WIN32)
#define STATIC_API extern "C" __declspec(dllexport)
#else
#define STATIC_API extern "C"
#endif

namespace {
namespace sv = static_v1;
namespace abi = sv::abi;
namespace catalog = sv::catalog;
namespace replay = sv::replay_input;
using Writer = sv::compact_events::Writer<>;
inline constexpr char runtime_sha[] = "850d14676efdc5b17f2fc0d8bcac2c1e4a7cf9b40c456ff48c6d9d082adfda4e";
// Generated cold wire-ID table from that exact runtime. The frozen catalog
// stores ScriptKind, but has no script-path strings. No hot lookup uses this.
inline constexpr std::array<std::string_view,catalog::kItemCount> expected_scripts{{
    "res://gd_core_items/AceofSpades.gd",
    "res://gd_core_items/Exclusive/AcornAce.gd",
    "res://gd_core_items/AcornCollar.gd",
    "res://gd_core_items/Exclusive/AmethystEgg.gd",
    "res://gd_core_items/Exclusive/AmethystWhelp.gd",
    "res://gd_core_items/Exclusive/AmuletUnidentified.gd",
    "res://gd_core_items/Exclusive/AmuletofAgility.gd",
    "res://gd_core_items/Exclusive/AmuletofAlchemy.gd",
    "res://gd_core_items/Exclusive/AmuletofDarkness.gd",
    "res://gd_core_items/Exclusive/AmuletofFeasting.gd",
    "res://gd_core_items/Exclusive/AmuletofFortune.gd",
    "res://gd_core_items/Exclusive/AmuletofLife.gd",
    "res://gd_core_items/Exclusive/AmuletofLight.gd",
    "res://gd_core_items/Exclusive/AmuletofSteel.gd",
    "res://gd_core_items/Exclusive/AmuletoftheWild.gd",
    "res://gd_core_items/Exclusive/AngelCrystal.gd",
    "res://gd_core_items/Exclusive/Anvil.gd",
    "res://gd_core_items/Exclusive/ArcaneBoots.gd",
    "res://gd_core_items/Exclusive/ArcaneIntellect.gd",
    "res://gd_core_items/Exclusive/ArmoredCouragePuppy.gd",
    "res://gd_core_items/Exclusive/ArmoredPowerPuppy.gd",
    "res://gd_core_items/Exclusive/ArmoredWisdomPuppy.gd",
    "res://gd_core_items/ArtifactStoneCold.gd",
    "res://gd_core_items/Exclusive/ArtifactStoneDeath.gd",
    "res://gd_core_items/ArtifactStoneHeat.gd",
    "res://gd_core_items/Exclusive/Automanaton.gd",
    "res://gd_core_items/Exclusive/Axe.gd",
    "res://gd_core_items/Exclusive/BadgerRune.gd",
    "res://gd_core_items/Exclusive/BadgerSpirit.gd",
    "res://gd_core_items/Exclusive/BagofGiving.gd",
    "res://gd_core_items/BagofStones.gd",
    "res://gd_core_items/Exclusive/Bagtacular.gd",
    "res://gd_core_items/Banana.gd",
    "res://gd_core_items/Exclusive/Battery.gd",
    "res://gd_core_items/Exclusive/Bazooka.gd",
    "res://gd_core_items/Exclusive/BerserkerBag.gd",
    "res://gd_core_items/Exclusive/Bewitchment.gd",
    "res://gd_core_items/Exclusive/BigBloodthorne.gd",
    "res://gd_core_items/Exclusive/BionicArmor.gd",
    "res://gd_core_items/Exclusive/BismuthCube.gd",
    "res://gd_core_items/Exclusive/Chess/BlackBishop.gd",
    "res://gd_core_items/Exclusive/Chess/BlackKing.gd",
    "res://gd_core_items/Exclusive/Chess/BlackKnight.gd",
    "res://gd_core_items/Exclusive/Chess/BlackPawn.gd",
    "res://gd_core_items/Exclusive/Chess/BlackQueen.gd",
    "res://gd_core_items/Exclusive/Chess/BlackRook.gd",
    "res://gd_core_items/BloodAmulet.gd",
    "res://gd_core_items/BloodGoobert.gd",
    "res://gd_core_items/Exclusive/BloodManipulation.gd",
    "res://gd_core_items/Bloodthorne.gd",
    "res://gd_core_items/BloodyDagger.gd",
    "res://gd_core_items/Blueberries.gd",
    "res://gd_core_items/Exclusive/Bomb.gd",
    "res://gd_core_items/Exclusive/BookofBasics.gd",
    "res://gd_core_items/Exclusive/BookofDarkness.gd",
    "res://gd_core_items/Exclusive/BookofIce.gd",
    "res://gd_core_items/Exclusive/BookofIce.gd",
    "res://gd_core_items/Exclusive/BookofLight.gd",
    "res://gd_core_items/Exclusive/BookofNature.gd",
    "res://gd_core_items/Exclusive/Boomerang.gd",
    "res://gd_core_items/BowandArrow.gd",
    "res://gd_core_items/Exclusive/BowlofTreats.gd",
    "res://gd_core_items/Exclusive/BoxofProsperity.gd",
    "res://gd_core_items/BoxofRiches.gd",
    "res://gd_core_items/Exclusive/BrassKnuckles.gd",
    "res://gd_core_items/Exclusive/Broccoli.gd",
    "res://gd_core_items/Exclusive/BroccoliGoobert.gd",
    "res://gd_core_items/Exclusive/Broccotree.gd",
    "res://gd_core_items/Broom.gd",
    "res://gd_core_items/Exclusive/BurningBanner.gd",
    "res://gd_core_items/Exclusive/BurningBlade.gd",
    "res://gd_core_items/BurningCoal.gd",
    "res://gd_core_items/Exclusive/BurningSpikes.gd",
    "res://gd_core_items/Exclusive/BurningSword.gd",
    "res://gd_core_items/BurningTorch.gd",
    "res://gd_core_items/Exclusive/BustedBlade.gd",
    "res://gd_core_items/Exclusive/BuytheHolyLight.gd",
    "res://gd_core_items/Exclusive/CapofBrilliance.gd",
    "res://gd_core_items/Carrot.gd",
    "res://gd_core_items/CarrotGoobert.gd",
    "res://gd_core_items/Exclusive/CatSpirit.gd",
    "res://gd_core_items/Exclusive/Cauldron.gd",
    "res://gd_core_items/Exclusive/ChainWhip.gd",
    "res://gd_core_items/Exclusive/Chainsaw.gd",
    "res://gd_core_items/Exclusive/ChargeSplitter.gd",
    "res://gd_core_items/Exclusive/Cheese.gd",
    "res://gd_core_items/Exclusive/CheeseGoobert.gd",
    "res://gd_core_items/Exclusive/ChessBoard.gd",
    "res://gd_core_items/Exclusive/ChessMaster.gd",
    "res://gd_core_items/Exclusive/ChiliGoobert.gd",
    "res://gd_core_items/Exclusive/ChiliPepper.gd",
    "res://gd_core_items/Gems/Amethyst.gd",
    "res://gd_core_items/Gems/Emerald.gd",
    "res://gd_core_items/Gems/Ruby.gd",
    "res://gd_core_items/Gems/Sapphire.gd",
    "res://gd_core_items/Gems/Topaz.gd",
    "res://gd_core_items/Exclusive/ChromeCube.gd",
    "res://gd_core_items/ClawsofAttack.gd",
    "res://gd_core_items/Exclusive/Cog.gd",
    "res://gd_core_items/Exclusive/CogBadge.gd",
    "res://gd_core_items/Exclusive/Coil.gd",
    "res://gd_core_items/Coins.gd",
    "res://gd_core_items/Exclusive/ConTrapTron.gd",
    "res://gd_core_items/CorruptedArmor.gd",
    "res://gd_core_items/Gems/CorruptedCrystal.gd",
    "res://gd_core_items/Exclusive/CouragePuppy.gd",
    "res://gd_core_items/Exclusive/CriticalPoison.gd",
    "res://gd_core_items/CritwoodStaff.gd",
    "res://gd_core_items/Crossblades.gd",
    "res://gd_core_items/Exclusive/Crow.gd",
    "res://gd_core_items/Crown.gd",
    "res://gd_core_items/Exclusive/Cthulhu.gd",
    "res://gd_core_items/Exclusive/Cubert.gd",
    "res://gd_core_items/Exclusive/Cupcake.gd",
    "res://gd_core_items/Exclusive/CupcakeDragon.gd",
    "res://gd_core_items/Exclusive/CupcakeGoobert.gd",
    "res://gd_core_items/Exclusive/CupcakeStaff.gd",
    "res://gd_core_items/CursedDagger.gd",
    "res://gd_core_items/CursedHairComb.gd",
    "res://gd_core_items/CustomerCard.gd",
    "res://gd_core_items/Dagger.gd",
    "res://gd_core_items/Exclusive/Daggerang.gd",
    "res://gd_core_items/DancingDragon.gd",
    "res://gd_core_items/Exclusive/DarkLantern.gd",
    "res://gd_core_items/Exclusive/DarkRitual.gd",
    "res://gd_core_items/DarkestLotus.gd",
    "res://gd_core_items/Darksaber.gd",
    "res://gd_core_items/Exclusive/DeathLotus.gd",
    "res://gd_core_items/DeathScythe.gd",
    "res://gd_core_items/DeckofCards.gd",
    "res://gd_core_items/Exclusive/DeerTotem.gd",
    "res://gd_core_items/DemonicFlask.gd",
    "res://gd_core_items/Exclusive/DevouringSphere.gd",
    "res://gd_core_items/Exclusive/DigDeeper.gd",
    "res://gd_core_items/Exclusive/DivinePotion.gd",
    "res://gd_core_items/DjinnLamp.gd",
    "res://gd_core_items/Exclusive/DoomCap.gd",
    "res://gd_core_items/Exclusive/DoubleAxe.gd",
    "res://gd_core_items/Exclusive/DoubleRainbow.gd",
    "res://gd_core_items/Exclusive/DraconicOrb.gd",
    "res://gd_core_items/Exclusive/DragonClaws.gd",
    "res://gd_core_items/Exclusive/DragonKnight.gd",
    "res://gd_core_items/Exclusive/DragonNest.gd",
    "res://gd_core_items/Exclusive/DragonSet.gd",
    "res://gd_core_items/Exclusive/DragonscaleArmor.gd",
    "res://gd_core_items/Exclusive/DragonskinBoots.gd",
    "res://gd_core_items/Exclusive/DualWielding.gd",
    "res://gd_core_items/Exclusive/Eat-o-matic.gd",
    "res://gd_core_items/Exclusive/EchoingBattlecry.gd",
    "res://gd_core_items/Eggscalibur.gd",
    "res://gd_core_items/Exclusive/ElectricTorch.gd",
    "res://gd_core_items/Exclusive/ElephantRune.gd",
    "res://gd_core_items/Exclusive/EmeraldEgg.gd",
    "res://gd_core_items/Exclusive/EmeraldWhelp.gd",
    "res://gd_core_items/Exclusive/EmployeeUniform.gd",
    "res://gd_core_items/Exclusive/EnchantedWeapons.gd",
    "res://gd_core_items/Exclusive/EnergyConversion.gd",
    "res://gd_core_items/Exclusive/EngineerBag2.gd",
    "res://gd_core_items/Exclusive/EngineerBox.gd",
    "res://gd_core_items/Exclusive/Everburning.gd",
    "res://gd_core_items/EvilCap.gd",
    "res://gd_core_items/Exclusive/EvilHat.gd",
    "res://gd_core_items/Exclusive/ExtraAngy.gd",
    "res://gd_core_items/Exclusive/ExtraBags.gd",
    "res://gd_core_items/FalconBlade.gd",
    "res://gd_core_items/Exclusive/FalseLife.gd",
    "res://gd_core_items/FancyFencingRapier.gd",
    "res://gd_core_items/Fanfare.gd",
    "res://gd_core_items/FannyPack.gd",
    "res://gd_core_items/Exclusive/Fedora.gd",
    "res://gd_core_items/Exclusive/FirePit.gd",
    "res://gd_core_items/Exclusive/FireShelly.gd",
    "res://gd_core_items/Exclusive/Flame.gd",
    "res://gd_core_items/Exclusive/FlameBadge.gd",
    "res://gd_core_items/Exclusive/FlameWhip.gd",
    "res://gd_core_items/Gems/Amethyst.gd",
    "res://gd_core_items/Gems/Emerald.gd",
    "res://gd_core_items/Gems/Ruby.gd",
    "res://gd_core_items/Gems/Sapphire.gd",
    "res://gd_core_items/Gems/Topaz.gd",
    "res://gd_core_items/Gems/Amethyst.gd",
    "res://gd_core_items/Gems/Emerald.gd",
    "res://gd_core_items/Gems/Ruby.gd",
    "res://gd_core_items/Gems/Sapphire.gd",
    "res://gd_core_items/Gems/Topaz.gd",
    "res://gd_core_items/Flute.gd",
    "res://gd_core_items/FlyAgaric.gd",
    "res://gd_core_items/Exclusive/ForestDragon.gd",
    "res://gd_core_items/Exclusive/ForgingHammer.gd",
    "res://gd_core_items/Exclusive/FortunasKiss.gd",
    "res://gd_core_items/Exclusive/FriendlyFire.gd",
    "res://gd_core_items/Exclusive/FrogPrince.gd",
    "res://gd_core_items/Exclusive/Frostbite.gd",
    "res://gd_core_items/Exclusive/FrozenBuckler.gd",
    "res://gd_core_items/Exclusive/FrozenFlame.gd",
    "res://gd_core_items/Exclusive/FullBodyProtection.gd",
    "res://gd_core_items/Exclusive/FurciferPrime.gd",
    "res://gd_core_items/Garlic.gd",
    "res://gd_core_items/Exclusive/Generator.gd",
    "res://gd_core_items/Exclusive/Ghost.gd",
    "res://gd_core_items/Exclusive/Gigawatz.gd",
    "res://gd_core_items/GingerbreadMan.gd",
    "res://gd_core_items/Exclusive/GirlPower.gd",
    "res://gd_core_items/GlovesofHaste.gd",
    "res://gd_core_items/Exclusive/GoldArmor.gd",
    "res://gd_core_items/Exclusive/GoldCube.gd",
    "res://gd_core_items/Goobert.gd",
    "res://gd_core_items/Goobert.gd",
    "res://gd_core_items/Greatsword.gd",
    "res://gd_core_items/Exclusive/Halberd.gd",
    "res://gd_core_items/Hammer.gd",
    "res://gd_core_items/Exclusive/Hardwood.gd",
    "res://gd_core_items/Exclusive/HawkRune.gd",
    "res://gd_core_items/HealingHerbs.gd",
    "res://gd_core_items/HealthPotion.gd",
    "res://gd_core_items/HeartContainer.gd",
    "res://gd_core_items/Exclusive/HeartShield.gd",
    "res://gd_core_items/HeartofDarkness.gd",
    "res://gd_core_items/Exclusive/HeartoftheCards.gd",
    "res://gd_core_items/Exclusive/HeavyDrinking.gd",
    "res://gd_core_items/Exclusive/Hedgehog.gd",
    "res://gd_core_items/HeroLongsword.gd",
    "res://gd_core_items/Exclusive/HeroShield.gd",
    "res://gd_core_items/HeroSword.gd",
    "res://gd_core_items/HeroicPotion.gd",
    "res://gd_core_items/Exclusive/HogusBogus.gd",
    "res://gd_core_items/Exclusive/Holdall.gd",
    "res://gd_core_items/HoloFireLizard.gd",
    "res://gd_core_items/HolyArmor.gd",
    "res://gd_core_items/Exclusive/HolyCollar.gd",
    "res://gd_core_items/HolySpear.gd",
    "res://gd_core_items/HungryBlade.gd",
    "res://gd_core_items/Exclusive/HyperHedgehog.gd",
    "res://gd_core_items/Exclusive/Hypercube.gd",
    "res://gd_core_items/Exclusive/IceArmor.gd",
    "res://gd_core_items/Exclusive/IceDragon.gd",
    "res://gd_core_items/Exclusive/IceFlower.gd",
    "res://gd_core_items/Exclusive/InnerPower.gd",
    "res://gd_core_items/Exclusive/InvestmentOpportunity.gd",
    "res://gd_core_items/Exclusive/Joker.gd",
    "res://gd_core_items/Exclusive/JustStats.gd",
    "res://gd_core_items/Exclusive/JynxStaff.gd",
    "res://gd_core_items/Jynxtorquilla.gd",
    "res://gd_core_items/Exclusive/Katana.gd",
    "res://gd_core_items/Exclusive/KingCrown.gd",
    "res://gd_core_items/Exclusive/KingGoobert.gd",
    "res://gd_core_items/Exclusive/KingoftheBling.gd",
    "res://gd_core_items/Exclusive/KnifetoMeetYou.gd",
    "res://gd_core_items/Exclusive/Laboratory.gd",
    "res://gd_core_items/Exclusive/LeafBadge.gd",
    "res://gd_core_items/LeatherArmor.gd",
    "res://gd_core_items/Bag.gd",
    "res://gd_core_items/LeatherBoots.gd",
    "res://gd_core_items/LeatherHelm.gd",
    "res://gd_core_items/Exclusive/LevelUp.gd",
    "res://gd_core_items/Exclusive/LightFlower.gd",
    "res://gd_core_items/LightGoobert.gd",
    "res://gd_core_items/Exclusive/LightningPotion.gd",
    "res://gd_core_items/Exclusive/LightningStaff.gd",
    "res://gd_core_items/Lightsaber.gd",
    "res://gd_core_items/Exclusive/LittleMimic.gd",
    "res://gd_core_items/Exclusive/LongSpear.gd",
    "res://gd_core_items/Exclusive/Lootbox.gd",
    "res://gd_core_items/LuckyBow.gd",
    "res://gd_core_items/Exclusive/LuckyCat.gd",
    "res://gd_core_items/LuckyClover.gd",
    "res://gd_core_items/LuckyPiggy.gd",
    "res://gd_core_items/Exclusive/LuckyShortbow.gd",
    "res://gd_core_items/Gems/LumpofCoal.gd",
    "res://gd_core_items/Exclusive/MageHat.gd",
    "res://gd_core_items/Exclusive/MagicBadge.gd",
    "res://gd_core_items/Exclusive/MagicCollar.gd",
    "res://gd_core_items/Exclusive/MagicMirror.gd",
    "res://gd_core_items/Exclusive/MagicRing.gd",
    "res://gd_core_items/MagicStaff.gd",
    "res://gd_core_items/MagicTorch.gd",
    "res://gd_core_items/Exclusive/MagiteccArmor.gd",
    "res://gd_core_items/Exclusive/ManaCrystal.gd",
    "res://gd_core_items/Exclusive/ManaMastery.gd",
    "res://gd_core_items/ManaOrb.gd",
    "res://gd_core_items/ManaPotion.gd",
    "res://gd_core_items/Exclusive/Mananana.gd",
    "res://gd_core_items/Manathirst.gd",
    "res://gd_core_items/Exclusive/Markswoman.gd",
    "res://gd_core_items/Exclusive/MechaBat.gd",
    "res://gd_core_items/Exclusive/MegaClover.gd",
    "res://gd_core_items/Exclusive/MercuryElemental.gd",
    "res://gd_core_items/Exclusive/MissFortune.gd",
    "res://gd_core_items/Exclusive/MoltenDagger.gd",
    "res://gd_core_items/Exclusive/MoltenGreatsword.gd",
    "res://gd_core_items/Exclusive/MoltenSpear.gd",
    "res://gd_core_items/Exclusive/MoltenSpear2.gd",
    "res://gd_core_items/Exclusive/MoonArmor.gd",
    "res://gd_core_items/MoonShield.gd",
    "res://gd_core_items/Exclusive/MoreStats.gd",
    "res://gd_core_items/MrStruggles.gd",
    "res://gd_core_items/Exclusive/MrsStruggles.gd",
    "res://gd_core_items/Exclusive/MushroomFarm.gd",
    "res://gd_core_items/Exclusive/NoRushPlease.gd",
    "res://gd_core_items/Exclusive/NullBlade.gd",
    "res://gd_core_items/Exclusive/ObsidianDragon.gd",
    "res://gd_core_items/Exclusive/OilLamp.gd",
    "res://gd_core_items/Exclusive/OnionCutter.gd",
    "res://gd_core_items/Exclusive/OwlSpirit.gd",
    "res://gd_core_items/Pan.gd",
    "res://gd_core_items/Pandamonium.gd",
    "res://gd_core_items/Exclusive/ParadiseBirb.gd",
    "res://gd_core_items/Gems/Amethyst.gd",
    "res://gd_core_items/Gems/Emerald.gd",
    "res://gd_core_items/Gems/Ruby.gd",
    "res://gd_core_items/Gems/Sapphire.gd",
    "res://gd_core_items/Gems/Topaz.gd",
    "res://gd_core_items/Exclusive/PerpetuumMobile.gd",
    "res://gd_core_items/PestilenceFlask.gd",
    "res://gd_core_items/Exclusive/Phoenix.gd",
    "res://gd_core_items/Exclusive/Phoenix2.gd",
    "res://gd_core_items/PiercingArrow.gd",
    "res://gd_core_items/Exclusive/PiggyPinata.gd",
    "res://gd_core_items/Exclusive/PiggyofRiches.gd",
    "res://gd_core_items/Piggybank.gd",
    "res://gd_core_items/Exclusive/PineProtector.gd",
    "res://gd_core_items/Pineapple.gd",
    "res://gd_core_items/Exclusive/PlasticCube.gd",
    "res://gd_core_items/PlatinCustomerCard.gd",
    "res://gd_core_items/PocketSand.gd",
    "res://gd_core_items/PoisonBow.gd",
    "res://gd_core_items/PoisonDagger.gd",
    "res://gd_core_items/Exclusive/PoisonFrog.gd",
    "res://gd_core_items/PoisonGoobert.gd",
    "res://gd_core_items/Exclusive/PoisonGrenade.gd",
    "res://gd_core_items/PoisonIvy.gd",
    "res://gd_core_items/Exclusive/PoisonShortbow.gd",
    "res://gd_core_items/Exclusive/PoisonSpear.gd",
    "res://gd_core_items/Exclusive/Pop.gd",
    "res://gd_core_items/Exclusive/PortableAltar.gd",
    "res://gd_core_items/Exclusive/Pot.gd",
    "res://gd_core_items/PotionBelt.gd",
    "res://gd_core_items/Exclusive/PowerPuppy.gd",
    "res://gd_core_items/Exclusive/PoweroftheMoon.gd",
    "res://gd_core_items/Present.gd",
    "res://gd_core_items/Exclusive/PrismaticSword.gd",
    "res://gd_core_items/Exclusive/PrismaticWand.gd",
    "res://gd_core_items/ProtectivePurse.gd",
    "res://gd_core_items/Pumpkin.gd",
    "res://gd_core_items/Exclusive/PuzzleBadge.gd",
    "res://gd_core_items/Exclusive/PuzzlebagJ.gd",
    "res://gd_core_items/Exclusive/PuzzlebagL.gd",
    "res://gd_core_items/Exclusive/PuzzlebagS.gd",
    "res://gd_core_items/Exclusive/PuzzlebagT.gd",
    "res://gd_core_items/Exclusive/PuzzlebagZ.gd",
    "res://gd_core_items/Exclusive/Puzzlebox.gd",
    "res://gd_core_items/Exclusive/RainbowBadge.gd",
    "res://gd_core_items/RainbowGoobert.gd",
    "res://gd_core_items/Exclusive/RainbowGoobertAdventurer.gd",
    "res://gd_core_items/Exclusive/RainbowGoobertBerserker.gd",
    "res://gd_core_items/Exclusive/RainbowGoobertEngineer.gd",
    "res://gd_core_items/Exclusive/RainbowGoobertMage.gd",
    "res://gd_core_items/Exclusive/RainbowGoobertPyromancer.gd",
    "res://gd_core_items/RainbowGoobertRanger.gd",
    "res://gd_core_items/Exclusive/RainbowOrb.gd",
    "res://gd_core_items/Exclusive/RainbowPotion.gd",
    "res://gd_core_items/Exclusive/RandomLoadoutBag.gd",
    "res://gd_core_items/RangerBag.gd",
    "res://gd_core_items/Exclusive/Rat.gd",
    "res://gd_core_items/Exclusive/RatChef.gd",
    "res://gd_core_items/Gems/Amethyst.gd",
    "res://gd_core_items/Gems/Emerald.gd",
    "res://gd_core_items/Gems/Ruby.gd",
    "res://gd_core_items/Gems/Sapphire.gd",
    "res://gd_core_items/Gems/Topaz.gd",
    "res://gd_core_items/Exclusive/RelicCase.gd",
    "res://gd_core_items/Exclusive/Repeater.gd",
    "res://gd_core_items/Exclusive/Resistor.gd",
    "res://gd_core_items/Exclusive/Reverse.gd",
    "res://gd_core_items/RibSawBlade.gd",
    "res://gd_core_items/Exclusive/Robodog.gd",
    "res://gd_core_items/Exclusive/Rope.gd",
    "res://gd_core_items/RubyChonk.gd",
    "res://gd_core_items/RubyEgg.gd",
    "res://gd_core_items/RubyWhelp.gd",
    "res://gd_core_items/Exclusive/Sandbag.gd",
    "res://gd_core_items/Exclusive/SapphireEgg.gd",
    "res://gd_core_items/Exclusive/SapphireWhelp.gd",
    "res://gd_core_items/Exclusive/Scale.gd",
    "res://gd_core_items/Exclusive/ScholarBag.gd",
    "res://gd_core_items/Exclusive/Scissorswords.gd",
    "res://gd_core_items/Exclusive/SealtheDeal.gd",
    "res://gd_core_items/Exclusive/SerpentStaff.gd",
    "res://gd_core_items/Exclusive/SewingCase.gd",
    "res://gd_core_items/Exclusive/ShamanMask.gd",
    "res://gd_core_items/Exclusive/ShellTotem.gd",
    "res://gd_core_items/Exclusive/Shelly.gd",
    "res://gd_core_items/Exclusive/ShepherdsCrook.gd",
    "res://gd_core_items/ShieldofValor.gd",
    "res://gd_core_items/Exclusive/Shielded.gd",
    "res://gd_core_items/Exclusive/ShinyMantle.gd",
    "res://gd_core_items/Exclusive/ShinyShell.gd",
    "res://gd_core_items/Weapon.gd",
    "res://gd_core_items/Shovel.gd",
    "res://gd_core_items/Gems/Skull.gd",
    "res://gd_core_items/Exclusive/SkullBadge.gd",
    "res://gd_core_items/Exclusive/SliceofBread.gd",
    "res://gd_core_items/Exclusive/SliceofToast.gd",
    "res://gd_core_items/Exclusive/SlimeTime.gd",
    "res://gd_core_items/Exclusive/Sloth.gd",
    "res://gd_core_items/Exclusive/SmellyBarrier.gd",
    "res://gd_core_items/Exclusive/SmithingForDummies.gd",
    "res://gd_core_items/Exclusive/Snake.gd",
    "res://gd_core_items/Exclusive/SnowStick.gd",
    "res://gd_core_items/Exclusive/Snowball.gd",
    "res://gd_core_items/Exclusive/Snowcake.gd",
    "res://gd_core_items/Exclusive/Snowman.gd",
    "res://gd_core_items/Exclusive/Snowmaster.gd",
    "res://gd_core_items/Exclusive/Solaris.gd",
    "res://gd_core_items/Exclusive/SpeakwithAnimals.gd",
    "res://gd_core_items/Spear.gd",
    "res://gd_core_items/SpectralDagger.gd",
    "res://gd_core_items/Exclusive/SpellScrollDark.gd",
    "res://gd_core_items/Exclusive/SpellScrollFrostbolt.gd",
    "res://gd_core_items/Exclusive/SpellScrollIce.gd",
    "res://gd_core_items/Exclusive/SpellScrollLight.gd",
    "res://gd_core_items/Exclusive/SpellScrollNature.gd",
    "res://gd_core_items/Exclusive/SpicyBanana.gd",
    "res://gd_core_items/Exclusive/SpikedCollar.gd",
    "res://gd_core_items/SpikedShield.gd",
    "res://gd_core_items/Exclusive/SpikedStaff.gd",
    "res://gd_core_items/Exclusive/SpikedWall.gd",
    "res://gd_core_items/Exclusive/SpintoWin.gd",
    "res://gd_core_items/Exclusive/SpiritBells.gd",
    "res://gd_core_items/Exclusive/SpringLoader.gd",
    "res://gd_core_items/Exclusive/Squirrel.gd",
    "res://gd_core_items/Exclusive/SquirrelArcher.gd",
    "res://gd_core_items/Exclusive/Recombobulator.gd",
    "res://gd_core_items/Exclusive/StaffofFire.gd",
    "res://gd_core_items/StaffofUnhealing.gd",
    "res://gd_core_items/StaminaSack.gd",
    "res://gd_core_items/Exclusive/StarofCourage.gd",
    "res://gd_core_items/Exclusive/SteelDragon.gd",
    "res://gd_core_items/SteelGoobert.gd",
    "res://gd_core_items/Stone.gd",
    "res://gd_core_items/Exclusive/StoneArmor.gd",
    "res://gd_core_items/Exclusive/StoneBadge.gd",
    "res://gd_core_items/Exclusive/StoneGloves.gd",
    "res://gd_core_items/Exclusive/StoneGolem.gd",
    "res://gd_core_items/StoneHelm.gd",
    "res://gd_core_items/Exclusive/StoneShoes.gd",
    "res://gd_core_items/StoneSkinPotion.gd",
    "res://gd_core_items/Exclusive/Stoned.gd",
    "res://gd_core_items/StorageCoffin.gd",
    "res://gd_core_items/StrongDemonicFlask.gd",
    "res://gd_core_items/Exclusive/StrongDivinePotion.gd",
    "res://gd_core_items/StrongHealthPotion.gd",
    "res://gd_core_items/HeroicPotion.gd",
    "res://gd_core_items/ManaPotion.gd",
    "res://gd_core_items/StrongPestilenceFlask.gd",
    "res://gd_core_items/StrongStoneSkinPotion.gd",
    "res://gd_core_items/Exclusive/StrongVampiricPotion.gd",
    "res://gd_core_items/Exclusive/SunArmor.gd",
    "res://gd_core_items/Exclusive/SunShield.gd",
    "res://gd_core_items/Exclusive/MagicRing.gd",
    "res://gd_core_items/Exclusive/TeslaCoil.gd",
    "res://gd_core_items/TheFool.gd",
    "res://gd_core_items/TheLovers.gd",
    "res://gd_core_items/ThornBow.gd",
    "res://gd_core_items/Exclusive/ThornElemental.gd",
    "res://gd_core_items/Exclusive/ThornShortbow.gd",
    "res://gd_core_items/ThornWhip.gd",
    "res://gd_core_items/Exclusive/Thornbloom.gd",
    "res://gd_core_items/Exclusive/Thornburst.gd",
    "res://gd_core_items/Exclusive/ThorsHammer.gd",
    "res://gd_core_items/Exclusive/ThunderDrake.gd",
    "res://gd_core_items/Exclusive/TigerRune.gd",
    "res://gd_core_items/Exclusive/TimeDilator.gd",
    "res://gd_core_items/Exclusive/TimeMelting.gd",
    "res://gd_core_items/Exclusive/TimePendant.gd",
    "res://gd_core_items/Exclusive/Toad.gd",
    "res://gd_core_items/Exclusive/ToastGoobert.gd",
    "res://gd_core_items/Exclusive/Toolbox.gd",
    "res://gd_core_items/Torch.gd",
    "res://gd_core_items/Exclusive/Turtle.gd",
    "res://gd_core_items/Exclusive/Twine.gd",
    "res://gd_core_items/Exclusive/TwineBadge.gd",
    "res://gd_core_items/Exclusive/Ukulele.gd",
    "res://gd_core_items/Exclusive/Ultima.gd",
    "res://gd_core_items/Exclusive/UnidentifiedSkill.gd",
    "res://gd_core_items/Exclusive/UniquelyUnique.gd",
    "res://gd_core_items/Exclusive/Recombobulator.gd",
    "res://gd_core_items/VampiricArmor.gd",
    "res://gd_core_items/Exclusive/VampiricCollar.gd",
    "res://gd_core_items/VampiricGloves.gd",
    "res://gd_core_items/Exclusive/VampiricPotion.gd",
    "res://gd_core_items/VampiricScythe.gd",
    "res://gd_core_items/VillainSword.gd",
    "res://gd_core_items/Exclusive/VineweaveBasket.gd",
    "res://gd_core_items/WalrusTusk.gd",
    "res://gd_core_items/Exclusive/Wand.gd",
    "res://gd_core_items/Exclusive/WandofDissonance.gd",
    "res://gd_core_items/Exclusive/WarScythe.gd",
    "res://gd_core_items/Exclusive/WaterElemental.gd",
    "res://gd_core_items/Whetstone.gd",
    "res://gd_core_items/Whetstone.gd",
    "res://gd_core_items/Exclusive/Whetstone3.gd",
    "res://gd_core_items/Exclusive/Chess/WhiteBishop.gd",
    "res://gd_core_items/Exclusive/Chess/WhiteKing.gd",
    "res://gd_core_items/Exclusive/Chess/WhiteKnight.gd",
    "res://gd_core_items/Exclusive/Chess/WhitePawn.gd",
    "res://gd_core_items/Exclusive/Chess/WhiteQueen.gd",
    "res://gd_core_items/Exclusive/Chess/WhiteRook.gd",
    "res://gd_core_items/White-EyesBlueDragon.gd",
    "res://gd_core_items/Exclusive/WingedBoots.gd",
    "res://gd_core_items/Exclusive/WisdomPuppy.gd",
    "res://gd_core_items/Exclusive/Wisp.gd",
    "res://gd_core_items/Exclusive/WolfBadge.gd",
    "res://gd_core_items/Exclusive/WolfEmblem.gd",
    "res://gd_core_items/Wolpertinger.gd",
    "res://gd_core_items/WoodenBuckler.gd",
    "res://gd_core_items/WoodenSword.gd",
    "res://gd_core_items/Exclusive/Wrench.gd",
    "res://gd_core_items/YggdrasilLeaf.gd"
}};

enum Error : std::int32_t {
    bad_arguments=-1, unsupported_mode=-2, unsupported_api=-3,
    unsupported_debug=-4, unsupported_numeric_domain=-5, registry_mismatch=-1000, registry_incomplete=-1001,
    runtime_identity_mismatch=-1002, resource_failure=-1100, unexpected_failure=-1101
};
thread_local std::int32_t last_error=0, failed_index=-1, registry_error=0;
thread_local bool registration_started=false, debug_events_requested=false,debug_origins_requested=false;
thread_local std::array<bool,catalog::kItemCount> registered_items{};
thread_local std::array<bool,catalog::kCharacters.size()> registered_characters{};
thread_local std::uint32_t registered_item_count=0, registered_character_count=0;
thread_local std::uint64_t batch_log_digest=0,batch_log_bytes=0,batch_log_events=0;

using DebugRow=sv::kernel_runner::DebugRow;
#ifndef STATIC_V1_EXTERN_TEMPLATES
namespace sv::kernel_runner {
inline int run_strict_a(void*& slot,sv::battle::BattleState& state,HostRunArgs& args) {
    return run_host_impl<true>(slot,state,args);
}
inline int run_des_b1(void*& slot,sv::battle::BattleState& state,HostRunArgs& args) {
    return run_host_impl<false>(slot,state,args);
}
inline void destroy_strict_a(void* slot) noexcept { destroy_host_impl<true>(slot); }
inline void destroy_des_b1(void* slot) noexcept { destroy_host_impl<false>(slot); }
inline void destroy_des_snapshot(void* slot) noexcept { destroy_des_snapshot_impl(slot); }
inline bool match_des_snapshot(const void* slot,const abi::PackedSide* player,const abi::PackedSide* opponent) noexcept {
    return match_des_snapshot_impl(slot,player,opponent);
}
inline void destroy_des_snapshot_cache(void* slot) noexcept { destroy_des_snapshot_cache_impl(slot); }
inline bool match_des_snapshot_cache(const void* slot,const abi::PackedSide* player,const abi::PackedSide* opponent) noexcept {
    return match_des_snapshot_cache_impl(slot,player,opponent);
}
}
#endif
struct Workspace {
    sv::battle::BattleState state;
    void* host=nullptr;
    void* des_host=nullptr;
    void* des_snapshot_cache=nullptr;
    const sv::events::EventStore* events_ptr=nullptr;
    std::unique_ptr<Writer> log;
    replay::HostDrawTable host_draws;
    std::vector<DebugRow> debug_rows;
    std::uint64_t des_dispatches=0,des_refreshes=0;
    bool has_state=false,host_current=false,des_current=false,complete=false,encoded=false;
    // Avoid value-initializing spare state arrays on first workspace creation.
    Workspace() noexcept {}
    ~Workspace() {
        sv::kernel_runner::destroy_strict_a(host);
        sv::kernel_runner::destroy_des_b1(des_host);
        sv::kernel_runner::destroy_des_snapshot_cache(des_snapshot_cache);
    }
};
thread_local std::unique_ptr<Workspace> workspace;
std::uint64_t bits(double value) noexcept { return std::bit_cast<std::uint64_t>(value); }
bool equal(double a,double b) noexcept { return bits(a)==bits(b); }
std::string_view text(const char* value) noexcept { return value?std::string_view(value):std::string_view{}; }
int find_item(const char* key) noexcept {
    if(!key)return -1;
    const auto name=text(key);
    for(const auto& item:catalog::kItems)if(item.key==name)return item.item_id;
    return -1;
}
void poison(std::int32_t error) noexcept {
    if(!registry_error)registry_error=error;
    last_error=registry_error;
}
bool registry_ready() noexcept {
    if(registry_error){last_error=registry_error;return false;}
    if(registration_started&&(registered_item_count!=catalog::kItemCount||
       registered_character_count!=catalog::kCharacters.size())) {
        last_error=registry_incomplete;return false;
    }
    return true;
}
bool options_in_domain(const abi::BattleOptions& options) noexcept {
    // Only max_time has a negative sentinel. Use the same domain on cache hits.
    return sv::rng_entry::argument(options.custom_health_multiplier)==sv::rng_entry::Status::ok &&
           ((bits(options.max_time)>>63)!=0 || sv::rng_entry::argument(options.max_time)==sv::rng_entry::Status::ok);
}
bool business_domain(const sv::input::SceneView& scene) noexcept {
    const auto bounded=[](double value) {
        return sv::rng_entry::argument(value)==sv::rng_entry::Status::ok;
    };
    if(!options_in_domain(*scene.options))return false;
    // Ignore finite negative sentinel values exactly where production does.
    // Classification is integer-only and does not add FP sticky flags.
    const auto effective=[&](double value) {
        return (bits(value)>>63)!=0||bounded(value);
    };
    for(const auto& view:scene.sides) {
        const auto& side=*view.source;
        for(double value:{side.health,side.stamina,side.base_max_stamina,side.regen,side.snapshot_stamina})
            if(!effective(value))return false;
    }
    return true;
}
bool replay_domain(const sv::startup::ReplayConfig& config) noexcept {
    const auto bounded=[](double value) { return sv::rng_entry::argument(value)==sv::rng_entry::Status::ok; };
    if(!bounded(config.util_time)||!bounded(config.idle[0])||!bounded(config.idle[1]))return false;
    for(std::uint16_t n=0;n<config.flicker_count;++n) {
        const auto& f=config.flickers[n];
        if(!bounded(f.position)||!bounded(f.speed)||!bounded(f.length))return false;
        for(double limit:f.limits)if(!bounded(limit))return false;
    }
    for(std::uint16_t n=0;n<config.pending_count;++n)
        if(!bounded(config.pending[n].left)||!bounded(config.pending[n].first_physics))return false;
    return true;
}
void invalidate() noexcept {
    if(!workspace)return;
    workspace->has_state=workspace->host_current=workspace->des_current=workspace->complete=workspace->encoded=false;
    workspace->events_ptr=nullptr;
    workspace->des_dispatches=workspace->des_refreshes=0;
    workspace->debug_rows.clear();
    if(workspace->log)workspace->log->reset(false);
}
std::string recipes(const catalog::ItemMetadata& item) {
    std::string result;
    for(std::uint32_t i=0;i<item.originating_recipes.count;++i) {
        const auto& recipe=catalog::kRecipes[item.originating_recipes.offset+i];
        if(i)result.push_back('\n');
        result.append(recipe.base_name);result.push_back('\t');
        for(std::uint32_t j=0;j<recipe.ingredients.count;++j) {
            if(j)result.push_back('|');
            result.append(catalog::kRecipeIngredients[recipe.ingredients.offset+j].name);
        }
        result.push_back('\t');
        for(std::uint32_t j=0;j<recipe.ingredients.count;++j) {
            if(j)result.push_back('|');
            result.push_back(catalog::kRecipeIngredients[recipe.ingredients.offset+j].consumed?'1':'0');
        }
    }
    return result;
}
bool same_event(const sv::events::Event& a,const sv::events::Event& b) noexcept {
    return bits(a.timestamp)==bits(b.timestamp)&&a.id==b.id&&a.parent==b.parent&&a.type==b.type&&a.target==b.target&&
        a.origin.kind==b.origin.kind&&a.origin.entity==b.origin.entity&&a.origin.stack==b.origin.stack&&
        a.params==b.params&&a.integer==b.integer&&bits(a.real)==bits(b.real)&&
        a.was_reflected==b.was_reflected&&a.was_used==b.was_used&&a.was_protected==b.was_protected&&
        a.was_resisted==b.was_resisted&&a.parameter_item==b.parameter_item;
}
struct ObservationRun {
    ObservationRun() noexcept { sv::observation::begin_run(); sv::assembly::candidate::begin_run(); }
    ~ObservationRun() { sv::observation::end_run(); }
};
// Independent experiments, frozen on first use. Default keeps the full
// 16-entry policy until calibrated end-to-end results justify a switch.
enum OpeningFlags : unsigned { ShareLookup = 1, SkipSeedRestore = 2, BypassSingleton = 4 };
unsigned opening_flags() noexcept {
    static const unsigned flags = []() -> unsigned {
        char value[2]{};
        if (GetEnvironmentVariableA("BACKPACK_NATIVE_OPENING", value, sizeof(value)) != 1 ||
            value[0] < '0' || value[0] > '7') return 0;
        return unsigned(value[0] - '0');
    }();
    return flags;
}
// Read once per process. Unknown bits or malformed values leave B1 unchanged.
unsigned grid_options() noexcept {
    static const unsigned options = []() -> unsigned {
        char value[3]{};
        const auto n = GetEnvironmentVariableA("BACKPACK_NATIVE_GRID", value, sizeof(value));
        if (!n) return 31;
        if (n >= sizeof(value)) return 0;
        unsigned bits = 0;
        for (unsigned i = 0; i < n; ++i) {
            if (value[i] < '0' || value[i] > '9') return 0;
            bits = 10 * bits + unsigned(value[i] - '0');
        }
        return bits <= 31 ? bits : 0;
    }();
    return options;
}
enum BatchFlags : unsigned { ShareExtents = 1, ShortChunks = 2 };
unsigned batch_flags() noexcept {
    static const unsigned flags = []() -> unsigned {
        char value[2]{};
        const auto n = GetEnvironmentVariableA("BACKPACK_NATIVE_BATCH_REUSE", value, sizeof(value));
        if (!n) return unsigned(ShareExtents | ShortChunks);
        if (n != 1 ||
            value[0] < '0' || value[0] > '3') return 0;
        return unsigned(value[0] - '0');
    }();
    return flags;
}
int run_in_workspace(Workspace& w,const abi::PackedSide* player,const abi::PackedSide* opponent,
                     const abi::BattleOptions* options,abi::BattleResult* output,bool training,bool emit_events,
                     bool require_natural,const replay::Request* request,int mode,void** snapshot_slot,
                     std::int32_t& err_out,bool dbg_events,bool dbg_origins,
                     std::uint64_t* log_digest,std::uint64_t* log_bytes,std::uint64_t* log_events,
                     bool record_logged=true,void** snapshot_cache=nullptr,
                     const sv::kernel_runner::des_snapshot_detail::PairExtent* prepared=nullptr) noexcept {
    err_out=0;
    w.has_state=w.host_current=w.des_current=w.complete=w.encoded=false;
    w.events_ptr=nullptr;w.des_dispatches=w.des_refreshes=0;
    w.debug_rows.clear();
    if(w.log)w.log->reset(false);
    const auto fail=[&](int error) {
        err_out=error;
        if(output)std::memset(output,0,sizeof(*output));
        return error;
    };
    if(!output||!options||!player||!opponent)return fail(bad_arguments);
    try {
        sv::input::SceneView scene;
        bool generated_backend=false;
        const unsigned flags = snapshot_cache && !record_logged ? opening_flags() : 0;
        sv::kernel_runner::des_snapshot_detail::Lookup lookup;
        const bool cache_fast=(mode==1&&!request&&!emit_events&&!dbg_events&&snapshot_cache&&*snapshot_cache&&
            ((prepared || (flags & ShareLookup))
                ? static_cast<const sv::kernel_runner::DesSnapshotCache*>(*snapshot_cache)->probe(player,opponent,lookup,prepared)
                : sv::kernel_runner::match_des_snapshot_cache(*snapshot_cache,player,opponent)));
        const bool slot_fast=(!cache_fast&&mode==1&&!request&&!emit_events&&!dbg_events&&snapshot_slot&&*snapshot_slot&&
                              sv::kernel_runner::match_des_snapshot(*snapshot_slot,player,opponent));
        const bool snap_fast=(cache_fast||slot_fast);
        if(snap_fast) {
            if(!sv::input::finite(options->custom_health_multiplier)||!sv::input::finite(options->max_time))
                return fail(-100-int(sv::input::Error::non_finite));
            if(!options_in_domain(*options))return fail(unsupported_numeric_domain);
            scene.sides[0].source=player;scene.sides[1].source=opponent;
            scene.options=options;scene.validated=false;
        } else {
            const auto input=sv::input::validate_c_api(player,opponent,options,
                {sv::kernel::admitted_kinds,catalog::kDefaultSockets},sv::input::Limits{},scene);
            if(!input)return fail(-100-int(input.error));
            if(!business_domain(scene))return fail(unsupported_numeric_domain);
            if(!sv::kernel::select_rule_backend(scene,generated_backend))return fail(-150);
        }
        sv::kernel_runner::HostRunArgs args{};
        args.scene=&scene;args.options=options;args.output=output;args.request=request;
        args.host_draws=&w.host_draws;args.log=&w.log;args.debug_rows=&w.debug_rows;
        args.events_ptr=&w.events_ptr;args.des_dispatches=&w.des_dispatches;args.des_refreshes=&w.des_refreshes;
        args.batch_log_digest=log_digest;args.batch_log_bytes=log_bytes;args.batch_log_events=log_events;
        args.encoded=&w.encoded;args.complete=&w.complete;args.has_state=&w.has_state;
        args.last_error=&err_out;args.snapshot_slot=snapshot_slot;args.snapshot_cache=snapshot_cache;
        args.generated_backend=generated_backend;args.training=training;args.mode=mode;
        args.emit_events=emit_events;args.require_natural=require_natural;
        args.debug_events_requested=dbg_events;args.debug_origins_requested=dbg_origins;
        args.record_logged=record_logged;
        args.lookup=lookup.cache ? &lookup : nullptr;
        args.prepared=prepared;
        args.skip_seed_restore=(flags & SkipSeedRestore)!=0;
        // A snapshot hit bypasses backend selection above. The restored host
        // selects the generated path in run_des, just as a cold host does.
        if (mode == 1) args.grid_options = grid_options();
        args.unsupported_numeric_domain=unsupported_numeric_domain;
        if(mode==0) {
            w.host_current=true;w.des_current=false;
            return sv::kernel_runner::run_strict_a(w.host,w.state,args);
        } else {
            w.host_current=false;w.des_current=true;
            return sv::kernel_runner::run_des_b1(w.des_host,w.state,args);
        }
    } catch(const std::bad_alloc&) { return fail(resource_failure); }
      catch(...) { return fail(unexpected_failure); }
}
int run(const abi::PackedSide* player,const abi::PackedSide* opponent,const abi::BattleOptions* options,
        abi::BattleResult* output,bool training,bool emit_events,bool require_natural,
        const replay::Request* request=nullptr,int mode=0,void** snapshot_slot=nullptr,
        bool record_logged=true,bool use_snapshot_cache=false) noexcept {
    ObservationRun observed_run;
    invalidate();
    last_error=0;
    const auto fail=[&](int error) {
        last_error=error;
        if(output)std::memset(output,0,sizeof(*output));
        return error;
    };
    if(!output||!options||!player||!opponent)return fail(bad_arguments);
    if(!registry_ready())return fail(last_error);
    try {
        if(!workspace)workspace=std::make_unique<Workspace>();
        return run_in_workspace(*workspace,player,opponent,options,output,training,emit_events,require_natural,
                                request,mode,snapshot_slot,last_error,debug_events_requested,debug_origins_requested,
                                &batch_log_digest,&batch_log_bytes,&batch_log_events,record_logged,
                                use_snapshot_cache?&workspace->des_snapshot_cache:nullptr);
    } catch(const std::bad_alloc&) { return fail(resource_failure); }
      catch(...) { return fail(unexpected_failure); }
}
namespace {
inline std::int32_t detect_physical_cores() noexcept {
    DWORD bytes = 0;
    (void)::GetLogicalProcessorInformationEx(RelationProcessorCore, nullptr, &bytes);
    if (bytes > 0 && ::GetLastError() == ERROR_INSUFFICIENT_BUFFER) {
        std::unique_ptr<unsigned char[]> buf(new (std::nothrow) unsigned char[bytes]);
        if (buf && ::GetLogicalProcessorInformationEx(
                RelationProcessorCore,
                reinterpret_cast<PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX>(buf.get()),
                &bytes)) {
            static_assert(RelationProcessorCore == 0 && offsetof(SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX, Size) == 4);
            const auto cores = sv::workers::count_cores(buf.get(), bytes);
            if (cores > 0) return cores;
        }
    }
    const auto hw = std::thread::hardware_concurrency();
    return hw > 0 ? static_cast<std::int32_t>(hw) : 1;
}

inline std::uint64_t hash_packed_side_content(const abi::PackedSide& side) noexcept {
    // Grouping is only a scheduling hint. Ineligible shapes still go through
    // normal validation. Never inspect backing beyond the referenced extents.
    sv::kernel_runner::des_snapshot_detail::SideExtent extent{};
    return sv::kernel_runner::des_snapshot_detail::compute_side_extent(side, extent)
        ? extent.digest : 0;
}

inline std::uint64_t hash_packed_pair(const abi::PackedSide& a, const abi::PackedSide& b) noexcept {
    const std::uint64_t ha = hash_packed_side_content(a);
    const std::uint64_t hb = hash_packed_side_content(b);
    return sv::kernel_runner::des_snapshot_detail::combine_digest(ha, hb);
}

struct PersistentPool {
    static constexpr std::int32_t max_workers = 64;
    struct Worker {
        std::unique_ptr<Workspace> ws;
        std::thread thread;
    };
    struct Chunk {
        std::int32_t begin = 0, end = 0;
        bool bypass_snapshot = false;
    };

    std::mutex dispatch_mu_;
    std::mutex mu_;
    std::condition_variable cv_work_;
    std::condition_variable cv_done_;
    // A sleeping worker may miss an entire batch while inactive. Publish its
    // membership with the generation, never read a future batch's worker count.
    static constexpr std::uint64_t worker_mask = 0xff;
    static_assert(max_workers <= worker_mask);
    std::atomic<std::uint64_t> epoch_{0};
    std::atomic<std::int32_t> remaining_workers_{0};
    std::vector<std::unique_ptr<Worker>> workers_;

    const abi::PackedSide* players_ = nullptr;
    const abi::PackedSide* opponents_ = nullptr;
    const abi::BattleOptions* options_ = nullptr;
    abi::BattleResult* outputs_ = nullptr;
    std::int32_t count_ = 0;
    bool training_ = false, require_natural_ = false, record_logged_ = true, use_snap_ = false;
    bool debug_origins_ = false;
    int mode_ = 0;

    std::vector<std::pair<std::uint64_t, std::int32_t>> hashed_idx_;
    std::vector<sv::kernel_runner::des_snapshot_detail::PairExtent> batch_extents_;
    std::vector<std::int32_t> order_;
    std::vector<Chunk> chunks_;
    std::vector<Chunk> scratch_chunks_;
    std::vector<std::int32_t> chunk_owner_;
    std::vector<std::int32_t> owner_counts_;
    std::vector<std::int32_t> owner_offsets_;
    std::array<std::atomic<std::int32_t>, max_workers> w_cur_{};
    std::array<std::int32_t, max_workers> w_end_{};
    std::array<std::int32_t, max_workers> fail_idx_{};
    std::array<std::int32_t, max_workers> fail_err_{};

    void run_worker_slice(std::int32_t wid, Workspace& w, std::int32_t n_w) noexcept {
        std::int32_t local_err = 0;
        const auto pop_chunk = [&](std::int32_t owner, Chunk& out) noexcept -> bool {
            const std::int32_t cidx = w_cur_[std::size_t(owner)].fetch_add(1, std::memory_order_relaxed);
            if (cidx >= w_end_[std::size_t(owner)]) return false;
            out = chunks_[std::size_t(cidx)];
            return true;
        };
        Chunk ch{};
        for (;;) {
            if (!pop_chunk(wid, ch)) {
                bool stolen = false;
                for (std::int32_t step = 1; step < n_w; ++step) {
                    const std::int32_t victim = (wid + step) % n_w;
                    if (pop_chunk(victim, ch)) { stolen = true; break; }
                }
                if (!stolen) break;
            }
            for (std::int32_t pos = ch.begin; pos < ch.end; ++pos) {
                const std::int32_t i = order_[std::size_t(pos)];
                // Hash order and theft do not preserve the caller's order.
                // A failed worker must still inspect lower original indices.
                if (i >= fail_idx_[std::size_t(wid)]) continue;
                const auto status = run_in_workspace(w, players_ + i, opponents_ + i, options_ + i, outputs_ + i,
                    training_, false, require_natural_, nullptr, mode_, nullptr,
                    local_err, false, debug_origins_, nullptr, nullptr, nullptr, record_logged_,
                    use_snap_ && !ch.bypass_snapshot ? &w.des_snapshot_cache : nullptr,
                    batch_extents_.empty() || ch.bypass_snapshot ? nullptr : &batch_extents_[i]);
                if (status < 0) {
                    fail_idx_[std::size_t(wid)] = i;
                    fail_err_[std::size_t(wid)] = status;
                }
            }
        }
    }

    void worker_loop(std::int32_t wid, Worker* self, std::uint64_t seen_epoch) noexcept {
        for (;;) {
            std::uint64_t cur = epoch_.load(std::memory_order_acquire);
            if (cur == seen_epoch) {
                for (int spin = 0; spin < 2000; ++spin) {
                    _mm_pause();
                    cur = epoch_.load(std::memory_order_acquire);
                    if (cur != seen_epoch) break;
                }
                if (cur == seen_epoch) {
                    std::unique_lock<std::mutex> lk(mu_);
                    cv_work_.wait(lk, [&] {
                        return epoch_.load(std::memory_order_acquire) != seen_epoch;
                    });
                    cur = epoch_.load(std::memory_order_acquire);
                }
            }
            seen_epoch = cur;
            const auto workers = static_cast<std::int32_t>(cur & worker_mask);
            if (wid < workers) {
                run_worker_slice(wid, *self->ws, workers);
                if (remaining_workers_.fetch_sub(1, std::memory_order_acq_rel) == 1) {
                    std::lock_guard<std::mutex> lk(mu_);
                    cv_done_.notify_one();
                }
            }
        }
    }

    void ensure_workers(std::int32_t workers) {
        const std::size_t needed = static_cast<std::size_t>(workers - 1);
        if (workers_.size() >= needed) return;
        workers_.reserve(needed); // no allocation after launching a joinable thread
        const auto initial = epoch_.load(std::memory_order_relaxed);
        while (workers_.size() < needed) {
            const auto wid = static_cast<std::int32_t>(workers_.size() + 1);
            auto w = std::make_unique<Worker>();
            w->ws = std::make_unique<Workspace>();
            auto* raw = w.get();
            w->thread = std::thread([this, wid, raw, initial] { worker_loop(wid, raw, initial); });
            workers_.push_back(std::move(w));
        }
    }

    int execute(Workspace& main_ws, const abi::PackedSide* players, const abi::PackedSide* opponents,
                const abi::BattleOptions* options, abi::BattleResult* outputs, std::int32_t count,
                bool training, int mode, bool require_natural, bool record_logged, bool use_snap,
                std::int32_t workers, std::int32_t& out_failed_idx) {
        std::lock_guard<std::mutex> dispatch_lk(dispatch_mu_);
        ensure_workers(workers);
        players_ = players; opponents_ = opponents; options_ = options; outputs_ = outputs;
        count_ = count; training_ = training; mode_ = mode;
        require_natural_ = require_natural; record_logged_ = record_logged; use_snap_ = use_snap;
        // Publish the caller's thread-local debug policy with this batch.
        debug_origins_ = debug_origins_requested;

        order_.resize(static_cast<std::size_t>(count));
        scratch_chunks_.clear();
        chunk_owner_.clear();

        batch_extents_.clear();
        if (use_snap) {
            const unsigned flags = training && !record_logged && !debug_origins_ ? batch_flags() : 0;
            hashed_idx_.resize(static_cast<std::size_t>(count));
            if (flags & ShareExtents) {
                using namespace sv::kernel_runner::des_snapshot_detail;
                // Construct before publishing the epoch. Readers address rows
                // by original index even after sorting and work stealing.
                batch_extents_.resize(static_cast<std::size_t>(count));
                for (std::int32_t i = 0; i < count; ++i) {
                    auto& row = batch_extents_[i];
                    row.player = PairExtent::prepare(players, i, i ? &batch_extents_[i-1].player : nullptr);
                    row.opponent = PairExtent::prepare(opponents, i, i ? &batch_extents_[i-1].opponent : nullptr);
                    hashed_idx_[i] = {combine_digest(row.player.digest, row.opponent.digest), i};
                }
            } else {
                for (std::int32_t i = 0; i < count; ++i)
                    hashed_idx_[static_cast<std::size_t>(i)] = {hash_packed_pair(players[i], opponents[i]), i};
            }
            std::sort(hashed_idx_.begin(), hashed_idx_.end(),
                [](const auto& x, const auto& y) { return x.first != y.first ? x.first < y.first : x.second < y.second; });
            for (std::int32_t i = 0; i < count; ++i)
                order_[static_cast<std::size_t>(i)] = hashed_idx_[static_cast<std::size_t>(i)].second;

            // Keep each pair on its preferred queue, but let idle workers
            // take two rows at a time instead of waiting on a long tail.
            const std::int32_t max_chunk = (flags & ShortChunks) ? 2
                : std::clamp<std::int32_t>(count / (workers * 3), 1, 16);
            std::int32_t g = 0, pos = 0;
            while (pos < count) {
                const auto h = hashed_idx_[static_cast<std::size_t>(pos)].first;
                std::int32_t end = pos + 1;
                while (end < count && hashed_idx_[static_cast<std::size_t>(end)].first == h) ++end;
                const std::int32_t owner = g % workers;
                for (std::int32_t c = pos; c < end; c += max_chunk) {
                    // Group size, not chunk size: a repeated pair may have
                    // been split into several one-row chunks for stealing.
                    const bool bypass = !record_logged && end == pos + 1 && (opening_flags() & BypassSingleton);
                    scratch_chunks_.push_back({c, std::min(c + max_chunk, end), bypass});
                    chunk_owner_.push_back(owner);
                }
                ++g; pos = end;
            }
        } else {
            for (std::int32_t i = 0; i < count; ++i) order_[static_cast<std::size_t>(i)] = i;
            for (std::int32_t c = 0; c < count; ++c) {
                scratch_chunks_.push_back({c, c + 1});
                chunk_owner_.push_back(c % workers);
            }
        }

        owner_counts_.assign(static_cast<std::size_t>(workers), 0);
        for (const auto own : chunk_owner_) ++owner_counts_[static_cast<std::size_t>(own)];
        owner_offsets_.resize(static_cast<std::size_t>(workers));
        std::int32_t total_chunks = 0;
        for (std::int32_t w = 0; w < workers; ++w) {
            owner_offsets_[static_cast<std::size_t>(w)] = total_chunks;
            w_cur_[std::size_t(w)].store(total_chunks, std::memory_order_relaxed);
            total_chunks += owner_counts_[static_cast<std::size_t>(w)];
            w_end_[std::size_t(w)] = total_chunks;
            fail_idx_[std::size_t(w)] = count;
            fail_err_[std::size_t(w)] = 0;
        }
        chunks_.resize(static_cast<std::size_t>(total_chunks));
        for (std::size_t i = 0; i < scratch_chunks_.size(); ++i) {
            const auto own = static_cast<std::size_t>(chunk_owner_[i]);
            chunks_[static_cast<std::size_t>(owner_offsets_[own]++)] = scratch_chunks_[i];
        }

        remaining_workers_.store(workers - 1, std::memory_order_relaxed);
        {
            std::lock_guard<std::mutex> lk(mu_);
            const auto next = (epoch_.load(std::memory_order_relaxed) | worker_mask) + 1;
            epoch_.store(next | static_cast<std::uint64_t>(workers), std::memory_order_release);
        }
        cv_work_.notify_all();

        run_worker_slice(0, main_ws, workers);

        if (remaining_workers_.load(std::memory_order_acquire) != 0) {
            for (int spin = 0; spin < 2000; ++spin) {
                _mm_pause();
                if (remaining_workers_.load(std::memory_order_acquire) == 0) break;
            }
            if (remaining_workers_.load(std::memory_order_acquire) != 0) {
                std::unique_lock<std::mutex> lk(mu_);
                cv_done_.wait(lk, [&] { return remaining_workers_.load(std::memory_order_acquire) == 0; });
            }
        }

        std::int32_t best_idx = count, best_err = 0;
        for (std::int32_t w = 0; w < workers; ++w) {
            if (fail_idx_[std::size_t(w)] < best_idx) {
                best_idx = fail_idx_[std::size_t(w)];
                best_err = fail_err_[std::size_t(w)];
            }
        }
        if (best_idx < count) { out_failed_idx = best_idx; return best_err; }
        return count;
    }
};

std::mutex g_persistent_pool_init_mu;
PersistentPool* g_persistent_pool = nullptr;
PersistentPool& persistent_pool() {
    std::lock_guard<std::mutex> lk(g_persistent_pool_init_mu);
    if (!g_persistent_pool) g_persistent_pool = new PersistentPool();
    return *g_persistent_pool;
}
} // namespace
int batch(const abi::PackedSide* players,const abi::PackedSide* opponents,const abi::BattleOptions* options,
          abi::BattleResult* outputs,std::int32_t count,bool training,int mode,int emit_events,bool require_natural,
          std::int32_t n_threads=1,bool record_logged=true,std::int32_t max_count=1024) noexcept {
    last_error=0;failed_index=-1;batch_log_digest=batch_log_bytes=batch_log_events=0;
    invalidate();
    const auto fail=[&](int error) {
        last_error=error;
        if(outputs&&count>0&&count<=max_count)std::memset(outputs,0,std::size_t(count)*sizeof(*outputs));
        return error;
    };
    if(count<0||count>max_count)return fail(bad_arguments);
    if(mode<0||mode>3)return fail(unsupported_mode);
    if(emit_events!=0&&emit_events!=1)return fail(bad_arguments);
    if(!count)return 0;
    if(!players||!opponents||!options||!outputs)return fail(bad_arguments);
    if(!registry_ready())return fail(last_error);
    const bool use_snap=(mode==1&&emit_events==0&&!debug_events_requested);
    static const std::int32_t kPhysicalCores = detect_physical_cores();
    const std::int32_t workers=sv::workers::batch_workers(n_threads,count,kPhysicalCores);
    if(count<=1||workers<=1||emit_events!=0||debug_events_requested||
       sv::observation::state.enabled||sv::assembly::candidate::state.enabled) {
        for(std::int32_t i=0;i<count;++i) {
            const auto status=run(players+i,opponents+i,options+i,outputs+i,training,emit_events!=0,require_natural,
                                  nullptr,mode,nullptr,record_logged,use_snap);
            if(status<0){failed_index=i;return fail(status);}
        }
        return count;
    }
    try {
        if(!workspace)workspace=std::make_unique<Workspace>();
        std::int32_t fail_idx = count;
        const int rc = persistent_pool().execute(*workspace, players, opponents, options, outputs, count,
            training, mode, require_natural, record_logged, use_snap, workers, fail_idx);
        if(rc < 0) { failed_index = fail_idx; return fail(rc); }
        return rc;
    } catch(const std::bad_alloc&) { return fail(resource_failure); }
      catch(...) { return fail(resource_failure); }
}
int replay_call(const abi::PackedSide* player,const abi::PackedSide* opponent,const abi::BattleOptions* options,
                abi::BattleResult* output,const replay::Request& request) noexcept {
    invalidate();last_error=0;failed_index=-1;batch_log_digest=batch_log_bytes=batch_log_events=0;
    const auto fail=[&](int error) {
        last_error=error;failed_index=0;
        if(output)std::memset(output,0,sizeof(*output));
        return error;
    };
    if(!options||!output||!player||!opponent)return fail(bad_arguments);
    const auto status=run(player,opponent,options,output,false,false,false,&request);
    if(status<0)failed_index=0;
    return status;
}
} // namespace

STATIC_API std::int32_t stage0_abi_version() noexcept { return 1; }
// Diagnostic only: select a real corresponding corpus subset using the same
// cold entrance as run(). No battle state,observer run,random draw or debug
// invalidation is performed. Formal timing calls run() directly and includes
// its one normal admission pass.
STATIC_API std::int32_t gd_static_v1_admission(const abi::PackedSide* player,
    const abi::PackedSide* opponent,const abi::BattleOptions* options) noexcept {
    struct RestoreFp { unsigned saved=_mm_getcsr();~RestoreFp(){_mm_setcsr(saved);} } restore;
    if(!player||!opponent||!options)return bad_arguments;
    if(!registry_ready())return last_error;
    try {
        sv::input::SceneView scene;
        const auto input=sv::input::validate_c_api(player,opponent,options,
            {sv::kernel::admitted_kinds,catalog::kDefaultSockets},sv::input::Limits{},scene);
        if(!input)return -100-int(input.error);
        if(!business_domain(scene))return unsupported_numeric_domain;
        bool generated=false;
        if(!sv::kernel::select_rule_backend(scene,generated))return -150;
        return generated?0:1;
    } catch(const std::bad_alloc&) {return resource_failure;}
      catch(...) {return unexpected_failure;}
}
STATIC_API void gd_stage0_oracle_enable(std::int32_t on) noexcept { sv::observation::enable(on!=0); }
STATIC_API void gd_static_assembly_enable(std::int32_t on) noexcept { sv::assembly::candidate::enable(on!=0); }
STATIC_API std::uint32_t gd_static_assembly_abi() noexcept { return sv::assembly::version; }
STATIC_API std::uint32_t gd_static_assembly_count() noexcept { return sv::assembly::candidate::state.writer.rows.size(); }
STATIC_API std::uint32_t gd_static_assembly_status() noexcept { return sv::assembly::candidate::state.writer.status; }
STATIC_API std::uint32_t gd_static_assembly_phase_mask() noexcept { return sv::assembly::candidate::state.phase_mask; }
STATIC_API std::uint32_t gd_static_assembly_row_size() noexcept { return sizeof(sv::assembly::Row); }
STATIC_API std::int32_t gd_static_assembly_copy(std::uint32_t index,sv::assembly::Row* out,std::uint32_t bytes) noexcept {
    return sv::assembly::candidate::copy(index,out,bytes);
}
STATIC_API std::uint32_t gd_stage0_oracle_count() noexcept { return sv::observation::state.count; }
STATIC_API std::uint32_t gd_stage0_oracle_status() noexcept { return sv::observation::state.errors; }
STATIC_API std::uint32_t gd_stage0_oracle_phase_mask() noexcept { return sv::observation::state.phase_mask; }
STATIC_API std::uint32_t gd_stage0_oracle_size() noexcept { return sizeof(sv::observation::Snapshot); }
STATIC_API std::int32_t gd_stage0_oracle_copy(std::uint32_t index,sv::observation::Snapshot* out,std::uint32_t bytes) noexcept {
    return sv::observation::copy(index,out,bytes);
}
STATIC_API std::int32_t stage0_run_batch(const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* results,std::int32_t n,std::int32_t mode,std::int32_t emit_events) noexcept {
    return batch(a,b,options,results,n,true,mode,emit_events,true);
}
STATIC_API std::int32_t stage0_last_error() noexcept { return last_error; }
STATIC_API std::int32_t gd_sim_last_error() noexcept { return last_error; }
STATIC_API std::int32_t stage0_failed_index() noexcept { return failed_index; }
STATIC_API std::uint32_t stage0_mxcsr() noexcept { return _mm_getcsr(); }
STATIC_API std::uint32_t stage0_item_count() noexcept { return workspace&&workspace->has_state?workspace->state.item_count:0; }
STATIC_API std::uint32_t stage0_event_count() noexcept {
    if(!workspace||!workspace->events_ptr)return 0;
    return (workspace->des_current||workspace->host_current)?workspace->events_ptr->logged_count:0;
}
STATIC_API std::int32_t stage0_copy_rng(std::uint64_t* output,std::uint32_t count) noexcept {
    if(!workspace||!workspace->has_state||!output||count!=10)return 0;
    unsigned i=0;
    for(const auto* r:{&workspace->state.rng.core,&workspace->state.rng.math}) {
        output[i++]=r->pcg.state;output[i++]=r->pcg.inc;output[i++]=r->current_seed;
        output[i++]=r->inc;output[i++]=r->randomized_flag;
    }
    return 1;
}
STATIC_API std::int32_t stage0_copy_event(std::uint32_t index,sv::events::Event* output,std::uint32_t size) noexcept {
    if(!workspace||(!workspace->host_current&&!workspace->des_current)||!workspace->events_ptr||!output||size!=sizeof(*output))return 0;
    const auto& store=*workspace->events_ptr;
    // A public training call may count rows without retaining their IDs.
    if(index>=store.logged_count || store.logged.size()!=store.logged_count)return 0;
    const auto& e=*store.get(store.logged[index]);
    // Expose semantic fields only; zero padding instead of exporting heap bytes.
    std::memset(output,0,sizeof(*output));
    output->timestamp=e.timestamp;output->id=e.id;output->parent=e.parent;output->type=e.type;output->target=e.target;
    output->origin.kind=e.origin.kind;output->origin.entity=e.origin.entity;output->origin.stack=e.origin.stack;
    output->params=e.params;output->integer=e.integer;output->real=e.real;
    output->was_reflected=e.was_reflected;output->was_used=e.was_used;
    output->was_protected=e.was_protected;output->was_resisted=e.was_resisted;output->parameter_item=e.parameter_item;
    return 1;
}
STATIC_API std::uint64_t stage0_log_size() noexcept {
    return workspace&&workspace->encoded?workspace->log->size():0;
}
STATIC_API std::int32_t stage0_copy_log(std::uint8_t* output,std::uint64_t capacity) noexcept {
    if(!workspace||!workspace->encoded||!output||capacity<workspace->log->size())return 0;
    std::memcpy(output,workspace->log->data(),workspace->log->size());return 1;
}
STATIC_API std::uint64_t stage0_batch_log_digest() noexcept { return batch_log_digest; }
STATIC_API std::uint64_t stage0_batch_log_bytes() noexcept { return batch_log_bytes; }
STATIC_API std::uint64_t stage0_batch_log_events() noexcept { return batch_log_events; }
STATIC_API std::uint64_t stage0_dispatches() noexcept { return workspace?workspace->des_dispatches:0; }
STATIC_API std::uint64_t stage0_refreshes() noexcept { return workspace?workspace->des_refreshes:0; }
STATIC_API std::int32_t stage0_validate_log() noexcept {
    if(!workspace||!workspace->encoded||(!workspace->host_current&&!workspace->des_current))return 0;
    try {
        const auto& w=*workspace;if(!w.events_ptr)return 0;const auto& store=*w.events_ptr;
        sv::compact_events::Reader reader(w.log->data(),w.log->size());
        auto replay=std::make_unique<Writer>(true);
        for(std::uint32_t i=0;i<store.logged_count;++i) {
            sv::events::Event decoded{};
            if(reader.read(decoded)!=sv::compact_events::Status::ok||!same_event(decoded,*store.get(store.logged[i]))||
               replay->write(decoded)!=sv::compact_events::Status::ok)return 0;
        }
        sv::events::Event end{};
        return reader.read(end)==sv::compact_events::Status::end&&replay->size()==w.log->size()&&
               std::memcmp(replay->data(),w.log->data(),replay->size())==0;
    } catch(...) { last_error=resource_failure;return 0; }
}

// BusinessState now owns vectors/references. Never export its C++ object bytes.
STATIC_API std::uint64_t stage0_business_size() noexcept { last_error=unsupported_api;return 0; }
STATIC_API std::int32_t stage0_copy_business(std::uint8_t*,std::uint64_t) noexcept { last_error=unsupported_api;return 0; }
STATIC_API const char* static_v1_runtime_sha256() noexcept { return runtime_sha; }
STATIC_API std::int32_t static_v1_authenticate_runtime_sha256(const char* value) noexcept {
    if(text(value)!=runtime_sha){poison(runtime_identity_mismatch);return 0;}
    return 1;
}
STATIC_API void gd_sim_init() noexcept {} // Catalog is already immutable and initialized.
STATIC_API void gd_sim_reset_registry() noexcept {
    registry_error=last_error=0;registration_started=true;
    registered_items.fill(false);registered_characters.fill(false);
    registered_item_count=registered_character_count=0;
}
STATIC_API std::int32_t gd_sim_find_item_id(const char* key) noexcept { return find_item(key); }
STATIC_API void gd_sim_register_character(std::int32_t id,const char* key,double health,double stamina,double regen,std::int32_t gold) noexcept {
    registration_started=true;
    if(id<0||std::size_t(id)>=catalog::kCharacters.size()){poison(registry_mismatch);return;}
    const auto& c=catalog::kCharacters[std::size_t(id)];
    if(text(key)!=c.key||!equal(health,c.health)||!equal(stamina,c.stamina)||!equal(regen,c.regen)||gold!=c.gold) {
        poison(registry_mismatch);return;
    }
    if(!registered_characters[std::size_t(id)]){registered_characters[std::size_t(id)]=true;++registered_character_count;}
}
STATIC_API std::int32_t gd_sim_register_item(
    const char* key,const char* script_path,std::int32_t sockets,const char* name,const char* identifier,
    std::int32_t minDam,std::int32_t maxDam,double staminaCost,std::int32_t block,double cd,double accuracy,
    std::int32_t canActivate,double chance,double chance2,double shopChance,std::int64_t tags,std::int64_t physics,
    std::int32_t rarity,std::int32_t price,std::int64_t classes,std::int32_t randomUniquePool,std::int32_t hasBattleRageEffect,
    const char* startsSubclass,const char* gateItem,std::int32_t animationScene,std::int32_t flickerAni,
    double flickerMinDist,double flickerMaxDist,double flickerMinSpeed,double flickerMaxSpeed,
    std::int32_t connectorReadyRoll,std::int32_t gemRoll,std::int32_t sceneDepth,std::int32_t releaseState,
    std::int64_t gainedStacks,std::int64_t removedStacks,std::int64_t usedStacks,
    const double* params,std::int32_t n_params,const double* extraCds,std::int32_t n_extraCds,
    const std::int64_t* types,std::int32_t n_types,const char* const* np_keys,const double* np_vals,std::int32_t n_np,
    const char* recipes_encoded) noexcept {
    registration_started=true;
    const auto reject=[](){poison(registry_mismatch);return -1;};
    const auto id=find_item(key);if(id<0)return reject();
    // Native wire IDs are assigned by the registration order. A fresh fixed
    // Runtime850d registration must retain that order; repeated identical
    // registrations remain legal after the item was authenticated once.
    if(!registered_items[std::size_t(id)]&&std::uint32_t(id)!=registered_item_count)return reject();
    const auto& m=catalog::kItems[std::size_t(id)];
    try {
        if(text(script_path?script_path:"res://gd_core_items/Item.gd")!=expected_scripts[std::size_t(id)]||
           text(name?name:key)!=m.name||text(identifier?identifier:key)!=m.identifier||sockets!=m.sockets||
           !equal(double(minDam),m.min_damage)||!equal(double(maxDam),m.max_damage)||!equal(staminaCost,m.stamina_cost)||
           !equal(double(block),m.block)||!equal(cd,m.cooldown)||!equal(accuracy,m.accuracy)||bool(canActivate)!=m.can_activate||
           !equal(chance,m.chance)||!equal(chance2,m.chance2)||!equal(shopChance,m.shop_chance)||
           tags!=m.tags||physics!=m.physics||rarity!=m.rarity||price!=m.price||classes!=m.classes||
           bool(randomUniquePool)!=m.random_unique_pool||bool(hasBattleRageEffect)!=m.has_battle_rage_effect||
           text(startsSubclass)!=m.starts_subclass||text(gateItem)!=m.gate_item||bool(animationScene)!=m.animation_scene||
           bool(flickerAni)!=m.flicker_ani||!equal(flickerMinDist,m.flicker_min_dist)||!equal(flickerMaxDist,m.flicker_max_dist)||
           !equal(flickerMinSpeed,m.flicker_min_speed)||!equal(flickerMaxSpeed,m.flicker_max_speed)||
           bool(connectorReadyRoll)!=m.connector_ready_roll||bool(gemRoll)!=m.gem_roll||sceneDepth!=m.scene_depth||
           releaseState!=m.release_state||gainedStacks!=m.gained_stacks||removedStacks!=m.removed_stacks||usedStacks!=m.used_stacks)
            return reject();
        // Runtime850d explicitly stores exactly ten numeric params on every item.
        if(n_params!=10||!params||n_extraCds<0||std::uint32_t(n_extraCds)!=m.extra_cooldowns.count||
           n_types<0||std::uint32_t(n_types)!=m.raw_types.count||n_np<0||std::uint32_t(n_np)!=m.named_order.count||
           (n_extraCds&&!extraCds)||(n_types&&!types)||(n_np&&(!np_keys||!np_vals)))return reject();
        for(std::size_t i=0;i<10;++i)if(!equal(params[i],m.p[i]))return reject();
        for(std::int32_t i=0;i<n_extraCds;++i)
            if(!equal(extraCds[i],catalog::kExtraCooldowns[m.extra_cooldowns.offset+std::uint32_t(i)]))return reject();
        for(std::int32_t i=0;i<n_types;++i)
            if(types[i]!=catalog::kRawTypes[m.raw_types.offset+std::uint32_t(i)])return reject();
        for(std::int32_t i=0;i<n_np;++i) {
            const auto p=catalog::kNamedOrder[m.named_order.offset+std::uint32_t(i)];
            if(text(np_keys[i])!=catalog::kParamNames[std::size_t(p)]||
               !equal(np_vals[i],catalog::param(static_cast<catalog::ItemKind>(id),p)))return reject();
        }
        if(text(recipes_encoded)!=recipes(m))return reject();
        if(!registered_items[std::size_t(id)]){registered_items[std::size_t(id)]=true;++registered_item_count;}
        return id;
    } catch(...) {poison(resource_failure);return -1;}
}
STATIC_API void gd_sim_set_dbg_events(std::int32_t on) noexcept {
    debug_events_requested=on!=0;
    if(!debug_events_requested&&workspace)workspace->debug_rows.clear();
}
STATIC_API void gd_sim_set_dbg_item_origins(std::int32_t on) noexcept {
    debug_origins_requested=on!=0;
}
STATIC_API std::int32_t gd_sim_dbg_event_count() noexcept {
    return workspace?static_cast<std::int32_t>(workspace->debug_rows.size()):0;
}
STATIC_API const char* gd_sim_dbg_event_line(std::int32_t index) noexcept {
    if(!workspace||index<0||std::size_t(index)>=workspace->debug_rows.size())return nullptr;
    return workspace->debug_rows[std::size_t(index)].line.c_str();
}
STATIC_API std::int32_t gd_sim_dbg_event_item_origin(std::int32_t index,const char** identifier,std::int32_t* cell) noexcept {
    if(!workspace||index<0||std::size_t(index)>=workspace->debug_rows.size())return -1;
    const auto& row=workspace->debug_rows[std::size_t(index)];
    if(row.item_status==1) {
        if(!identifier||!cell)return -1;
        *identifier=row.identifier;std::memcpy(cell,row.cell,sizeof(row.cell));
    }
    return row.item_status;
}
STATIC_API std::int32_t gd_sim_dbg_event_gem_origin(std::int32_t index,const char** gem,const char** host,std::int32_t* coordinates) noexcept {
    if(!workspace||index<0||std::size_t(index)>=workspace->debug_rows.size())return -1;
    const auto& row=workspace->debug_rows[std::size_t(index)];
    if(row.gem_status==1) {
        if(!gem||!host||!coordinates)return -1;
        *gem=row.gem;*host=row.host;std::memcpy(coordinates,row.coordinates,sizeof(row.coordinates));
    }
    return row.gem_status;
}
STATIC_API void gd_sim_run_one(const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output) noexcept {
    (void)batch(a,b,options,output,1,false,0,0,false);
}
STATIC_API void gd_sim_run_one_training(const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output) noexcept {
    (void)batch(a,b,options,output,1,true,1,0,false,1,false);
}
STATIC_API void gd_sim_run_batch(std::int32_t n,const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output,std::int32_t n_threads) noexcept {
    (void)batch(a,b,options,output,n,false,0,0,false,n_threads);
}
STATIC_API void gd_sim_run_batch_training(std::int32_t n,const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output,std::int32_t n_threads) noexcept {
    (void)batch(a,b,options,output,n,true,1,0,false,n_threads,false,65536);
}
STATIC_API void gd_sim_run_one_replay_v2(const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output,const replay::RawReplayInitial* initial) noexcept {
    replay::Request request;request.entry=replay::Entry::ReplayV2;request.initial=initial;
    (void)replay_call(a,b,options,output,request);
}
STATIC_API void gd_sim_run_one_replay_buff_state(const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output,const replay::RawReplayInitial* initial,
    const replay::RawReplayBuffState* buffs) noexcept {
    replay::Request request;request.entry=replay::Entry::BuffState;request.initial=initial;request.buffs=buffs;
    (void)replay_call(a,b,options,output,request);
}
STATIC_API void gd_sim_run_one_replay_engine_rng(const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output,const replay::RawReplayInitial* initial,
    const replay::RawReplayBuffState* buffs,const replay::RawReplayEngineRng* engine) noexcept {
    replay::Request request;request.entry=replay::Entry::EngineRng;request.initial=initial;request.buffs=buffs;request.engine=engine;
    (void)replay_call(a,b,options,output,request);
}
STATIC_API void gd_sim_run_one_replay_scene_delays(const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output,const replay::RawReplayInitial* initial,
    const replay::RawReplayBuffState* buffs,const replay::RawReplayEngineRng* engine) noexcept {
    replay::Request request;request.entry=replay::Entry::SceneDelays;request.initial=initial;request.buffs=buffs;request.engine=engine;
    request.scene_delays=1;(void)replay_call(a,b,options,output,request);
}
STATIC_API void gd_sim_run_one_replay_native_clock(const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output,const replay::RawReplayInitial* initial,
    const replay::RawReplayBuffState* buffs,const replay::RawReplayEngineRng* engine,
    std::int32_t scene_delays,double util_time) noexcept {
    replay::Request request;request.entry=replay::Entry::NativeClock;request.initial=initial;request.buffs=buffs;request.engine=engine;
    request.scene_delays=scene_delays;request.util_time=util_time;(void)replay_call(a,b,options,output,request);
}
STATIC_API std::int32_t gd_sim_run_one_replay_host_phases(const abi::PackedSide* a,const abi::PackedSide* b,
    const abi::BattleOptions* options,abi::BattleResult* output,const replay::RawReplayInitial* initial,
    const replay::RawReplayBuffState* buffs,const replay::RawReplayEngineRng* engine,
    std::int32_t scene_delays,double util_time,const replay::RawReplayHostDraw* draws,std::int32_t count) noexcept {
    // Production rejects an empty HostDraw call;valid rows are consumed at the
    // original before-idle/after-tick sites by the shared strict frame driver.
    if(count<=0||!draws) {
        invalidate();last_error=bad_arguments;failed_index=0;
        batch_log_digest=batch_log_bytes=batch_log_events=0;
        if(output)std::memset(output,0,sizeof(*output));
        return bad_arguments;
    }
    replay::Request request;request.entry=replay::Entry::HostPhases;request.initial=initial;request.buffs=buffs;request.engine=engine;
    request.scene_delays=scene_delays;request.util_time=util_time;request.host_draws=draws;request.host_draw_count=count;
    const auto status=replay_call(a,b,options,output,request);
    return status<0?status:0;
}
#undef STATIC_API
