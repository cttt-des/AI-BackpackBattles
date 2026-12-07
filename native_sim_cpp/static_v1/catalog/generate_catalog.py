"""Export the bound519 registry to constexpr data; no DLL/build/simulation.

Only this catalog directory is written. The source runtime and every original
recording remain read-only. Regeneration is deterministic and records raw and
canonical runtime identities separately. Metadata alone is not rule support.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
RUNTIME=ROOT/"backpack_native/gd_core_runtime.json"
RUNTIME_SHA="850d14676efdc5b17f2fc0d8bcac2c1e4a7cf9b40c456ff48c6d9d082adfda4e"
SEMANTIC_SHA="55bdd068cf3308547de78b45abbed4bf4f57e8253fbec82313a99578defa00ae"
BINDING_SHA="6fa822d05c75aa04da7269c349e0d257857fb786f7c6f3e82aa9fa58f407e5ca"
KEYWORDS=set("alignas alignof and and_eq asm atomic_cancel atomic_commit atomic_noexcept auto bitand bitor bool break case catch char char8_t char16_t char32_t class compl concept const consteval constexpr constinit const_cast continue co_await co_return co_yield decltype default delete do double dynamic_cast else enum explicit export extern false float for friend goto if inline int long mutable namespace new noexcept not not_eq nullptr operator or or_eq private protected public reflexpr register reinterpret_cast requires return short signed sizeof static static_assert static_cast struct switch synchronized template this thread_local throw true try typedef typeid typename union unsigned using virtual void volatile wchar_t while xor xor_eq".split())
# C++ field, runtime key, explicit registration default. No per-item values here.
DOUBLES=[("min_damage","minDam",0),("max_damage","maxDam",0),("cooldown","cd",0.),
 ("accuracy","accuracy",100.),("stamina_cost","staminaCost",0.),("block","block",0.),
 ("chance","chance",0.),("chance2","chance2",0.),("shop_chance","shopChance",0.),
 ("critical_chance","__core_crit_chance",0.),("critical_multiplier","__core_crit_multiplier",2.),
 ("block_chance","__compat_block_chance",0.),("flicker_speed","__visual_base_speed",1.),
 ("anim_speed_min","animSpeedMin",.8),("anim_speed_max","animSpeedMax",1.2),
 ("flicker_min_dist","flickerMinDist",.1),("flicker_max_dist","flickerMaxDist",3.),
 ("flicker_min_speed","flickerMinSpeed",.3),("flicker_max_speed","flickerMaxSpeed",1.)]
INTS=[("rarity","rarity",0),("price","price",0),("scene_depth","sceneDepth",2),("release_state","releaseState",1),
      ("item_index","index",0)]
MASKS=[("tags","tags",0),("classes","classes",0),("gained_stacks","gainedStacks",0),
 ("removed_stacks","removedStacks",0),("used_stacks","usedStacks",0),("physics","physics",0)]
BOOLS=[("can_activate","canActivate",True),("random_unique_pool","randomUniquePool",False),
 ("has_battle_rage_effect","hasBattleRageEffect",False),("animation_scene","animationScene",False),
 ("flicker_ani","flickerAni",False),("connector_ready_roll","connectorReadyRoll",False),("gem_roll","gemRoll",False)]
TRAITS=("is_bag","is_weapon","is_food","is_pet","is_gem","can_modify_chance","has_inventory_duration","has_start_of_battle",
        "pre_damage_early","pre_damage_late","dealt_damage","charge_received","charge_left","start_of_battle_dynamic")


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf8")
def rel(path):return Path(path).resolve().relative_to(ROOT).as_posix()
def ident(name,prefix=""):
    result=re.sub(r"[^A-Za-z0-9_]","_",name)
    if not result or result[0].isdigit() or result in KEYWORDS or result.startswith("_"):result="p_"+result
    return prefix+result
def unique_symbols(names,prefix=""):
    result={};used=set()
    for i,name in enumerate(names):
        symbol=ident(name,prefix)
        if symbol in used:symbol+="_"+str(i)
        used.add(symbol);result[name]=symbol
    return result
def f64(value):
    value=float(value)
    if not math.isfinite(value):raise ValueError("nonfinite metadata")
    if value==0.:return "-0.0" if math.copysign(1.,value)<0 else "0.0"
    return value.hex()
def bits(value):return struct.pack("<d",float(value)).hex()
def quoted(value):return json.dumps(str(value),ensure_ascii=True)
def array(type_name,rows,name):
    return "inline constexpr std::array<"+type_name+", "+str(len(rows))+"> "+name+"{{\n"+",\n".join(rows)+"\n}};\n"
def span(offset,count):return "{"+str(offset)+", "+str(count)+"}"
def code_only(text):
    lines=[]
    for line in text.splitlines():
        quote=None;escape=False;end=len(line)
        for i,ch in enumerate(line):
            if escape:escape=False;continue
            if ch=="\\" and quote:escape=True;continue
            if quote:
                if ch==quote:quote=None
            elif ch in ("'",'"'):quote=ch
            elif ch=="#":end=i;break
        lines.append(line[:end])
    return "\n".join(lines)


def script_inventory(runtime):
    sources={};scripts=[];all_names=set();all_groups=set()
    baseline=json.loads((ROOT/"docs/validation/native_1_1_10_source.json").read_bytes())["files"]
    headers={}
    for header in sorted((ROOT/"native_sim_cpp/versions/1.1.10/gen/hdrs").glob("*.hpp")):
        text=header.read_text(encoding="utf8")
        match=re.search(r"struct\s+(\w+)\s*:\s*public\s+(\w+)",text)
        if match:headers[match.group(1)]=(match.group(2),set(re.findall(r"\bfn_(\w+)\(",text)),header)
    # Include all core/base source for literal defaults, not just leaf filenames.
    for folder in ("gd_core","gd_core_items"):
        for path in sorted((ROOT/"native_sim_cpp"/folder).rglob("*.gd")):
            text=path.read_text(encoding="utf-8-sig");sources[rel(path)]=sha(path)
            code=code_only(text)
            all_names.update(re.findall(r"\bgetP(?:_m)?\(\s*['\"]([^'\"]+)['\"]",code))
            all_groups.update(re.findall(r"\b(?:hasParam|modifyParam(?:_add)?)\(\s*['\"]([^'\"]+)['\"]",code))
    by_script=collections.defaultdict(list)
    for index,(key,row) in enumerate(runtime["items"].items()):by_script[row["script"]].append((index,key))
    for script,aliases in by_script.items():
        path=ROOT/"native_sim_cpp"/script.removeprefix("res://")
        if not path.is_file():raise ValueError("script missing: "+script)
        text=path.read_text(encoding="utf-8-sig")
        cpp="Gd__"+re.sub(r"[^A-Za-z0-9_]","_",script.removeprefix("res://").removesuffix(".gd").replace("/","__"))
        header=ROOT/"native_sim_cpp/versions/1.1.10/gen/hdrs"/(cpp+".hpp")
        ht=header.read_text(encoding="utf8");sources[rel(header)]=sha(header)
        if sources[rel(header)]!=baseline[header.relative_to(ROOT/"native_sim_cpp/versions/1.1.10").as_posix()]:
            raise ValueError("authoritative class header changed: "+script)
        base=re.search(r"^extends\s+([^\n#]+)",text,re.M)
        parent=re.search(r"struct\s+"+re.escape(cpp)+r"\s*:\s*public\s+(\w+)",ht)
        chain=[];own_methods=set();query_owners={}
        queries=("isBag","isGem","isWeapon","canModifyChance","hasInventoryDuration","hasStartofBattle")
        current=cpp
        while True:
            if current not in headers:raise ValueError("unknown item lineage: "+current)
            ancestor,methods,ancestor_header=headers[current]
            key=ancestor_header.relative_to(ROOT/"native_sim_cpp/versions/1.1.10").as_posix()
            sources[rel(ancestor_header)]=sha(ancestor_header)
            if sources[rel(ancestor_header)]!=baseline[key]:raise ValueError("ancestor header changed")
            chain.append(current)
            for query in queries:
                if query in methods and query not in query_owners:query_owners[query]=current
            if current=="Gd__gd_core__CoreItem":break
            own_methods.update(methods);current=ancestor
        scripts.append({"script_id":len(scripts),"path":script,"source":rel(path),"source_sha256":sha(path),
            "cpp_class":cpp,"cpp_parent":parent.group(1) if parent else None,"header":rel(header),"header_sha256":sha(header),
            "extends":base.group(1).strip() if base else None,"item_ids":[x[0] for x in aliases],"item_names":[x[1] for x in aliases],
            "cpp_lineage":chain,"methods_above_core_item":sorted(own_methods),"query_owners":query_owners,
            "local_methods":re.findall(r"^func\s+(\w+)",text,re.M),
            "literal_param_names":sorted(set(re.findall(r"\bgetP(?:_m)?\(\s*['\"]([^'\"]+)['\"]",code_only(text))))})
    return scripts,sources,all_names,all_groups


def geometry_recipe_inventory(scripts):
    """Authenticate whole Source bodies;this is metadata,not rule admission.

    No body compilation/corpus scan occurs here. Unknown owners retain an
    Unsupported recipe for the cold whole-input gate instead of an empty one.
    """
    generator=ROOT/"native_sim_cpp/static_v1/generator"
    sys.path.insert(0,str(generator))
    import frontend as F
    program=F.load_program()
    path=generator/"geometry_extension_atoms_contract.json"
    proof=json.loads(path.read_bytes())
    bindings={**proof['source_bindings'],**proof['dependency_source_bindings']}
    for key,binding in bindings.items():
        source,method=binding['source'],binding['method']
        target=program.method(source,method)
        if not target or target[0]!=source:raise ValueError('geometry source owner changed:'+key)
        if (hashlib.sha256(program.sources[source].encode('utf8')).hexdigest()!=binding['effective_source_sha256'] or
                hashlib.sha256(canonical(F.serialize(target[1]))).hexdigest()!=binding['method_ast_sha256']):
            raise ValueError('geometry source/AST changed:'+key)
        for frozen in binding['frozen_cpp']:
            if sha(ROOT/frozen['path'])!=frozen['sha256']:raise ValueError('geometry CPP changed:'+key)
    recipe_symbols={'line_up_one':'LineUpOne','select_up_down':'SelectUpDown','select_up_left':'SelectUpLeft'}
    owners={}
    for name,recipe in proof['recipes'].items():
        target=program.method(recipe['declaring_source'],recipe['method'])
        if target[0]!=recipe['declaring_source'] or F.serialize(target[1])!=recipe['expected_exact_ast']:
            raise ValueError('geometry exact recipe differs:'+name)
        owners[target[0]]=recipe_symbols[name]
    core='gd_core/CoreItem.gd';result={};audit=[]
    for script in scripts:
        leaf=script['path'].removeprefix('res://')
        targets={name:program.method(leaf,name) for name in (
            'getAffectedCellsAfterRotate_primary','getAffectedCellsAfterRotate_secondary',
            'getAffectedCellsAfterRotate','getAffectedCells_noRotate','getAffectedPoints')}
        common=all(targets[name] and targets[name][0]==core for name in targets if name!='getAffectedCellsAfterRotate_primary')
        primary=targets['getAffectedCellsAfterRotate_primary']
        recipe=('None' if primary and primary[0]==core else owners.get(primary[0] if primary else None,'Unsupported')) if common else 'Unsupported'
        result[script['path']]=recipe
        audit.append({'script':script['path'],'recipe':recipe,'owners':{name:value[0] if value else None for name,value in targets.items()}})
    return result,{'source_contract':rel(path),'source_contract_sha256':sha(path),
        'authentication':'Exact declaring owner+whole FuncDecl+effective source+frozen CPP;not wire ID/name matching.',
        'recipe_counts_by_script':dict(collections.Counter(result.values())),
        'scripts':audit,'native_validated':False}


def build():
    if sha(RUNTIME)!=RUNTIME_SHA or sha(ROOT/"backpack_native/sim.py")!=BINDING_SHA:raise ValueError("bound registration input changed")
    data=json.loads(RUNTIME.read_bytes())
    if hashlib.sha256(canonical(data)).hexdigest()!=SEMANTIC_SHA:raise ValueError("semantic runtime changed")
    if len(data["items"])!=519:raise ValueError("registry count differs")
    scripts,sources,literal_names,literal_groups=script_inventory(data)
    if len(scripts)!=492:raise ValueError("script alias count differs")
    script_by_path={row["path"]:row for row in scripts}
    geometry_recipes,geometry_audit=geometry_recipe_inventory(scripts)
    names=list(data["items"]);item_symbols=unique_symbols(names,"Item_")
    param_names=sorted(set().union(*(row["descr"].get("namedParams",{}) for row in data["items"].values()))|literal_names)
    param_symbols=unique_symbols(param_names);param_index={name:i for i,name in enumerate(param_names)}
    groups=sorted({name.split("_",1)[0] for name in param_names}|literal_groups);group_symbols=unique_symbols(groups);group_index={name:i for i,name in enumerate(groups)}
    script_symbols={row["path"]:ident(row["path"].removeprefix("res://").removesuffix(".gd")) for row in scripts}
    if len(set(script_symbols.values()))!=492:raise ValueError("script symbol collision")
    for script in scripts:script["script_symbol"]=script_symbols[script["path"]]
    rows=[];order=[];sorted_order=[];base_inverse=[];presence=[];param_values=[];local_group_slots=[];group_order=[]
    extra=[];types=[];recipes=[];ingredients=[];cells=[];affected=[];rotations=[]
    for item_id,(name,raw) in enumerate(data["items"].items()):
        desc=raw["descr"];named=desc.get("namedParams") or {};original_order=list(named)
        sorted_names=[];inverse={}
        for key in original_order:
            position=0
            for i,old in enumerate(sorted_names):
                if old.startswith(key):position=i+1
            sorted_names.insert(position,key);inverse[key.split("_",1)[0]]=key
        order_span=(len(order),len(original_order));order.extend(param_index[x] for x in original_order)
        sorted_span=(len(sorted_order),len(sorted_names));sorted_order.extend(param_index[x] for x in sorted_names)
        base_inverse.append([param_index[inverse[g]] if g in inverse else 65535 for g in groups])
        local_groups=list(dict.fromkeys(key.split("_",1)[0] for key in original_order))
        group_span=(len(group_order),len(local_groups));group_order.extend(group_index[key] for key in local_groups)
        local_index={key:i for i,key in enumerate(local_groups)}
        local_group_slots.append([local_index.get(key,65535) for key in groups])
        words=[0]*((len(param_names)+63)//64)
        for key in named:words[param_index[key]//64]|=1<<(param_index[key]%64)
        presence.append(words);param_values.append([f64(named.get(key,0.)) for key in param_names])
        params=[float(x) for x in desc.get("params",[])]
        if len(params)!=10:raise ValueError("positional params are not10: "+name)
        extra_span=(len(extra),len(desc.get("extraCds",[])));extra.extend(float(x) for x in desc.get("extraCds",[]))
        types_span=(len(types),len(desc.get("types",[])));types.extend(int(x) for x in desc.get("types",[]))
        type_mask=sum(1<<int(x) for x in set(desc.get("types",[])))
        recipe_span=(len(recipes),len(desc.get("originatingRecipes",[])))
        for recipe in desc.get("originatingRecipes",[]):
            if len(recipe["i"])!=len(recipe["c"]):raise ValueError("recipe flags differ")
            ingredient_span=(len(ingredients),len(recipe["i"]))
            for key,consumed in zip(recipe["i"],recipe["c"]):ingredients.append((key,names.index(key) if key in names else -1,bool(consumed)))
            recipes.append((recipe["b"],names.index(recipe["b"]) if recipe["b"] in names else -1,ingredient_span))
        rotation_span=(len(rotations),len(raw.get("rot",{})))
        for degrees,geometry in raw.get("rot",{}).items():
            col_span=(len(cells),len(geometry["collision"]));cells.extend(tuple(int(x) for x in p) for p in geometry["collision"])
            aff_span=(len(affected),len(geometry["affected"]))
            for color,points in geometry["affected"].items():
                cell_span=(len(cells),len(points));cells.extend(tuple(int(x) for x in p) for p in points);affected.append((int(color),cell_span))
            cf=geometry["charge_frame"];rotations.append((int(degrees),col_span,aff_span,(int(cf[0]),int(cf[1]))))
        normalized={field:float(desc.get(key,default)) for field,key,default in DOUBLES}
        for field,key in (("min_damage","minDam"),("max_damage","maxDam"),("block","block")):
            normalized[field]=float(int(desc.get(key,0)))
        # These scene fields are NOT arguments of gd_sim_register_item. The
        # actual CoreItem.ready path uses literal0.8/1.2 (CoreItem.gd:1050).
        # Keep raw scene values below for audit;never silently import them into
        # the registered strict descriptor (Onion Cutter differs in the JSON).
        normalized["anim_speed_min"],normalized["anim_speed_max"]=.8,1.2
        normalized.update({field:int(desc.get(key,default)) for field,key,default in INTS+MASKS})
        normalized.update({field:bool(desc.get(key,default)) for field,key,default in BOOLS})
        normalized["sockets"]=int(raw.get("sockets",desc.get("sockets",0)))
        script_info=script_by_path[raw["script"]];methods=set(script_info["methods_above_core_item"]);owners=script_info["query_owners"]
        core="Gd__gd_core__CoreItem"
        bag_owner=owners.get("isBag");gem_owner=owners.get("isGem")
        if bag_owner!=core and not str(bag_owner).endswith("__Bag"):raise ValueError("nonconstant isBag override")
        if gem_owner!=core and not str(gem_owner).endswith("__Gem"):raise ValueError("nonconstant isGem override")
        chance_owner=owners.get("canModifyChance")
        if chance_owner==core:can_chance=normalized["chance"]>0
        elif str(chance_owner).endswith("__Gem"):can_chance=False
        elif str(chance_owner).endswith("__TigerRune"):can_chance=True
        else:raise ValueError("unknown canModifyChance override: "+str(chance_owner))
        duration_owner=owners.get("hasInventoryDuration")
        if str(duration_owner).endswith("__ElephantRune"):duration=False
        elif str(duration_owner).endswith("__Item"):duration="dur" in inverse
        else:raise ValueError("unknown hasInventoryDuration override: "+str(duration_owner))
        start_owner=owners.get("hasStartofBattle");dynamic_start=str(start_owner).endswith("__MagicRing")
        if start_owner!=core and not dynamic_start:raise ValueError("unknown hasStartofBattle override")
        normalized.update(is_bag=bag_owner!=core,is_gem=gem_owner!=core,is_weapon=4 in desc["types"],is_food=2 in desc["types"],is_pet=3 in desc["types"],
            can_modify_chance=can_chance,has_inventory_duration=duration,has_start_of_battle="onCombatStart" in methods and not dynamic_start,
            start_of_battle_dynamic=dynamic_start,pre_damage_early="onPreDealDamage_early" in methods,pre_damage_late="onPreDealDamage_late" in methods,
            dealt_damage="onDealtDamage" in methods,charge_received="onChargeReceived" in methods,charge_left="onChargeLeft" in methods)
        rows.append({"item_id":item_id,"kind_symbol":item_symbols[name],"key":name,"script_id":script_by_path[raw["script"]]["script_id"],
            "no_rotate_recipe":geometry_recipes[raw['script']],
            "script":raw["script"],"params_f64_le":[bits(x) for x in params],"named_f64_le":{key:bits(value) for key,value in named.items()},
            "audit_only_unregistered_scene_anim":[desc.get("animSpeedMin"),desc.get("animSpeedMax")],
            "named_order":original_order,"sorted_param_names":sorted_names,"param_bases_inverted":inverse,
            "p":params,"fields":normalized,"type_mask":type_mask,"name":desc.get("name",name),"identifier":desc.get("identifier",name),
            "extra_cooldowns":extra_span,"types":types_span,"originating_recipes":recipe_span,"rotations":rotation_span,
            "param_group_span":group_span,"param_group_count":len(local_groups),"param_group_local_slots":{key:local_index[key] for key in local_groups},
            "named_order_span":order_span,"sorted_order_span":sorted_span,"starts_subclass":str(desc.get("startsSubclass","") or ""),"gate_item":str(desc.get("gateItem","") or "")})
    h=["#pragma once\n// Generated by generate_catalog.py from runtime850d / canonical55bdd.\n// Shared readonly data; never embed/copy this catalog in a per-battle state.\n#include <array>\n#include <cstddef>\n#include <cstdint>\n#include <string_view>\nnamespace static_v1::catalog {\n",
       "enum class ItemKind : std::uint16_t {\n"+",\n".join("  "+item_symbols[name]+" = "+str(i) for i,name in enumerate(names))+",\n  None = 65535\n};\n",
       "enum class ScriptKind : std::uint16_t {\n"+",\n".join("  "+script_symbols[x["path"]]+" = "+str(x["script_id"]) for x in scripts)+"\n};\n",
       "enum class NoRotateRecipe : std::uint8_t { None, LineUpOne, SelectUpDown, SelectUpLeft, Unsupported };\n",
       "enum class ParamKey : std::uint16_t {\n"+",\n".join("  "+param_symbols[x]+" = "+str(param_index[x]) for x in param_names)+",\n  None = 65535\n};\nusing ParamId = ParamKey;\n",
       "enum class ParamGroup : std::uint16_t {\n"+",\n".join("  "+group_symbols[x]+" = "+str(group_index[x]) for x in groups)+",\n  None = 65535\n};\nusing BaseParamId = ParamGroup;\n",
       "inline constexpr std::size_t kItemCount=519, kScriptCount=492, kParamCount="+str(len(param_names))+", kGroupCount="+str(len(groups))+";\n",
       "struct Span { std::uint32_t offset, count; };\nstruct Cell { std::int16_t x,y; };\nstruct AffectedGroup { std::int32_t color; Span cells; };\nstruct RotationGeometry { std::int32_t degrees; Span collision, affected; Cell charge_frame; };\nstruct RecipeIngredient { std::string_view name; std::int32_t item_id; bool consumed; };\nstruct Recipe { std::string_view base_name; std::int32_t base_id; Span ingredients; };\n",
       "struct ItemRuleParams {\n"+"".join("  double "+param_symbols[key]+";\n" for key in param_names)+"};\n",
       "struct ItemMetadata {\n  std::int32_t item_id; ScriptKind script;\n  std::string_view key,name,identifier,starts_subclass,gate_item;\n  std::int32_t sockets;\n"+
       "".join("  double "+field+";\n" for field,_,_ in DOUBLES)+"".join("  std::int32_t "+field+";\n" for field,_,_ in INTS)+
       "".join("  std::int64_t "+field+";\n" for field,_,_ in MASKS)+"".join("  bool "+field+";\n" for field,_,_ in BOOLS)+
       "".join("  bool "+field+";\n" for field in TRAITS)+
       "  std::uint64_t types;\n  std::array<double,10> p;\n  Span extra_cooldowns,raw_types,originating_recipes,rotations,named_order,sorted_named_order,param_groups;\n  std::uint8_t extra_cooldown_count;\n  std::uint16_t param_group_count;\n  constexpr bool has_type(std::int32_t type) const noexcept { return type>=0 && type<64 && (types&(std::uint64_t{1}<<type))!=0; }\n};\n"]
    h.append(array("ItemRuleParams",["  {"+",".join(values)+"}" for values in param_values],"kRuleParams"))
    h.append(array("std::array<std::uint64_t,"+str((len(param_names)+63)//64)+">",["  {{"+",".join(str(x)+"ULL" for x in words)+"}}" for words in presence],"kNamedPresence"))
    h.append(array("std::array<std::uint16_t,kGroupCount>",["  {{"+",".join(map(str,values))+"}}" for values in base_inverse],"kBaseInverse"))
    h.append(array("std::array<std::uint16_t,kGroupCount>",["  {{"+",".join(map(str,values))+"}}" for values in local_group_slots],"kLocalGroupSlots"))
    h.append(array("ParamGroup",["  static_cast<ParamGroup>("+str(x)+")" for x in group_order],"kParamGroupOrder"))
    h.append(array("ParamKey",["  static_cast<ParamKey>("+str(x)+")" for x in order],"kNamedOrder"))
    h.append(array("ParamKey",["  static_cast<ParamKey>("+str(x)+")" for x in sorted_order],"kSortedNamedOrder"))
    h.append(array("double",["  "+f64(x) for x in extra],"kExtraCooldowns"))
    h.append(array("std::int32_t",["  "+str(x) for x in types],"kRawTypes"))
    h.append(array("RecipeIngredient",["  {"+quoted(n)+","+str(i)+","+str(c).lower()+"}" for n,i,c in ingredients],"kRecipeIngredients"))
    h.append(array("Recipe",["  {"+quoted(n)+","+str(i)+","+span(*s)+"}" for n,i,s in recipes],"kRecipes"))
    h.append(array("Cell",["  {"+str(x)+","+str(y)+"}" for x,y in cells],"kCells"))
    h.append(array("AffectedGroup",["  {"+str(color)+","+span(*s)+"}" for color,s in affected],"kAffectedGroups"))
    h.append(array("RotationGeometry",["  {"+str(deg)+","+span(*col)+","+span(*aff)+",{"+str(cf[0])+","+str(cf[1])+"}}" for deg,col,aff,cf in rotations],"kRotations"))
    initializers=[]
    for row in rows:
        values=[str(row["item_id"]),"ScriptKind::"+script_symbols[row["script"]]]+[quoted(row[k]) for k in ("key","name","identifier","starts_subclass","gate_item")]+[str(row["fields"]["sockets"])]
        values.extend(f64(row["fields"][field]) for field,_,_ in DOUBLES)
        values.extend(str(row["fields"][field]) for field,_,_ in INTS+MASKS)
        values.extend(str(row["fields"][field]).lower() for field,_,_ in BOOLS)
        values.extend(str(row["fields"][field]).lower() for field in TRAITS)
        values.extend((str(row["type_mask"])+"ULL","{{"+",".join(f64(x) for x in row["p"])+"}}"))
        values.extend(span(*row[key]) for key in ("extra_cooldowns","types","originating_recipes","rotations","named_order_span","sorted_order_span","param_group_span"))
        values.append(str(row["extra_cooldowns"][1]))
        values.append(str(row["param_group_count"]))
        initializers.append("  {"+",".join(values)+"}")
    h.append(array("ItemMetadata",initializers,"kItems"))
    h.append(array("NoRotateRecipe",["  NoRotateRecipe::"+row['no_rotate_recipe'] for row in rows],"kNoRotateRecipes"))
    h.append(array("std::int32_t",["  "+str(row["fields"]["sockets"]) for row in rows],"kDefaultSockets"))
    h.append("struct CharacterMetadata { std::int32_t class_id; std::string_view key; double health,stamina,regen; std::int32_t gold; bool valid; };\n")
    characters=[]
    for key,cid in sorted(data["classes"].items(),key=lambda pair:pair[1]):
        raw=data["characters"][key]
        characters.append({"class_id":int(cid),"key":key,"health":float(raw.get("health",25.)),"stamina":float(raw.get("stamina",5.)),
            "regen":float(raw.get("regen",1.)),"gold":int(raw.get("gold",13)),"valid":True})
    h.append(array("CharacterMetadata",["  {"+str(r["class_id"])+","+quoted(r["key"])+","+",".join(f64(r[k]) for k in ("health","stamina","regen"))+","+str(r["gold"])+",true}" for r in characters],"kCharacters"))
    h.append("inline constexpr const auto& kCharacterDefaults=kCharacters;\n")
    h.append(array("double ItemRuleParams::*",["  &ItemRuleParams::"+param_symbols[key] for key in param_names],"kParamMembers"))
    h.append(array("ParamGroup",["  ParamGroup::"+group_symbols[key.split("_",1)[0]] for key in param_names],"kParamGroups"))
    h.append(array("std::string_view",["  "+quoted(key) for key in param_names],"kParamNames"))
    h.append(array("std::string_view",["  "+quoted(key) for key in groups],"kGroupNames"))
    h.append("""constexpr std::size_t index(ItemKind k) noexcept { return static_cast<std::size_t>(k); }
constexpr const ItemMetadata& item_meta(ItemKind k) noexcept { return kItems[index(k)]; }
constexpr const ItemRuleParams& params(ItemKind k) noexcept { return kRuleParams[index(k)]; }
constexpr double extra_cooldown(const ItemMetadata& m,std::size_t slot) noexcept { return kExtraCooldowns[m.extra_cooldowns.offset+slot]; }
constexpr double extra_cooldown(ItemKind k,std::size_t slot) noexcept { return extra_cooldown(item_meta(k),slot); }
template<ParamKey P> constexpr double param(ItemKind k) noexcept {
  static_assert(static_cast<std::size_t>(P)<kParamCount);
  return params(k).*kParamMembers[static_cast<std::size_t>(P)];
}
constexpr double param(ItemKind k,ParamKey p) noexcept { return params(k).*kParamMembers[static_cast<std::size_t>(p)]; }
constexpr double param(ItemKind k,std::size_t slot) noexcept { return item_meta(k).p[slot]; }
inline constexpr std::uint16_t kNoParamSlot=65535;
// Immutable values have a dense field slot common to all kinds;absent raw
// names containFloat+0. Mutable modifiers use a distinct kind-local group slot.
constexpr std::uint16_t param_value_slot(ItemKind,ParamKey p) noexcept { return static_cast<std::uint16_t>(p); }
constexpr std::uint16_t param_group_slot(ItemKind k,ParamGroup p) noexcept { return kLocalGroupSlots[index(k)][static_cast<std::size_t>(p)]; }
constexpr bool has_named_param(ItemKind k,ParamKey p) noexcept {
  const auto i=static_cast<std::size_t>(p); return (kNamedPresence[index(k)][i/64]&(std::uint64_t{1}<<(i%64)))!=0;
}
template<ParamKey P> constexpr bool has_named_param(ItemKind k) noexcept { return has_named_param(k,P); }
constexpr ParamGroup param_group(ItemKind k,ParamKey p) noexcept {
  return has_named_param(k,p)?kParamGroups[static_cast<std::size_t>(p)]:ParamGroup::None;
}
constexpr std::uint16_t param_modifier_slot(ItemKind k,ParamKey p) noexcept {
  return has_named_param(k,p)?param_group_slot(k,kParamGroups[static_cast<std::size_t>(p)]):kNoParamSlot;
}
constexpr ParamKey full_param_for_group(ItemKind k,ParamGroup p) noexcept {
  return static_cast<ParamKey>(kBaseInverse[index(k)][static_cast<std::size_t>(p)]);
}
constexpr bool has_param_group(ItemKind k,ParamGroup p) noexcept { return full_param_for_group(k,p)!=ParamKey::None; }
template<int Type> constexpr bool has_type(ItemKind k) noexcept {
  static_assert(Type>=0 && Type<64); return (item_meta(k).types&(std::uint64_t{1}<<Type))!=0;
}
// These accessors require caller-certified ItemKind/ParamKey/slot. None is an
// identity sentinel, never a valid index. Missing RAW named keys return f64+0;
// getP_m must use per-item param_group plus current mutable add/mult state.
static_assert(kItems.size()==519 && kRuleParams.size()==519);
static_assert(static_cast<std::size_t>(ItemKind::Item_Whetstone)==499);
} // namespace static_v1::catalog
""")
    catalog={"schema_version":1,"status":"metadata_export_only_not_native_rule_validation","runtime_raw_sha256":RUNTIME_SHA,
        "runtime_canonical_sha256":SEMANTIC_SHA,"binding_sha256":BINDING_SHA,"registry_order":"JSON items insertion order; same NativeSimulator._register_runtime and gd_sim_register_item",
        "item_count":519,"script_count":492,"runtime_named_key_count":len(set().union(*(x["descr"].get("namedParams",{}) for x in data["items"].values()))),
        "param_keys":[{"id":param_index[key],"key":key,"symbol":param_symbols[key],"group_id":group_index[key.split("_",1)[0]],"group_symbol":group_symbols[key.split("_",1)[0]],"registration_type":"f64"} for key in param_names],
        "param_groups":[{"id":group_index[key],"key":key,"symbol":group_symbols[key]} for key in groups],"scripts":scripts,"items":rows,"characters":characters,
        "sources":sources,"generator_sha256":sha(__file__),
        "no_rotate_geometry":geometry_audit,
        "trait_semantics":{"method_facts":"Authoritative generated header lineage through CoreItem;callbacks are method presence,including empty methods,not inferred damage/chance.",
            "category_queries":"is_bag/is_gem are inherited method constants;is_weapon is descriptor type4;food/pet are initial descriptor type2/3. Runtime hasType uses instance dynamic/ring masks too.",
            "dynamic_start_of_battle":"Magic Ring/Superior Ring:has_start_of_battle is initial false,start_of_battle_dynamic=true;Host must dispatch the live effectDict query.",
            "chance_duration_overrides":"Gem canModifyChance=false;TigerRune=true;ElephantRune hasInventoryDuration=false;other base queries use registered chance or hasParam base.",
            "initial_scalar_defaults":"critical_chance0/critical_multiplier2 are CoreItem initial/reset defaults before subclass callbacks. block_chance0 and flicker_speed1 are compatibility defaults,not replacements for Shield.rollChance or sampled flicker velocity.",
            "modifier_slots":"Global ParamGroup IDs are NOT per-item slots. kLocalGroupSlots maps actual descriptor groups to local slots;absent writes require runtime closure,not silent dropping."},
        "authoritative_source_manifest_sha256":sha(ROOT/"docs/validation/native_1_1_10_source.json"),
        "descriptor_materialization_source":{"path":"native_sim_cpp/versions/1.1.10/engine_wrapper.cpp","sha256":sha(ROOT/"native_sim_cpp/versions/1.1.10/engine_wrapper.cpp")},
        "generation_recipe_sha256":sha(ROOT/"native_sim_cpp/generation/1.1.10/recipe.json"),
        "generation_recipe_lock_sha256":sha(ROOT/"native_sim_cpp/generation/1.1.10/recipe.lock.json"),
        "native_validated":False,"rules_implemented_claimed":False}
    return {"catalog.hpp":"".join(h).encode("utf8"),"catalog.json":(json.dumps(catalog,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf8")}


def corpus_inventory():
    stage=ROOT/"output/_v1110";sys.path.insert(0,str(stage))
    import check_native_corpus_gate as proof
    reference_plan=stage/"native_host_observed_reference_plan.json";refs=proof.reference_index(reference_plan)
    data=json.loads(RUNTIME.read_bytes());names=list(data["items"]);ids={key:i for i,key in enumerate(names)}
    anchor_source=ROOT/"native_sim_cpp/stage0/item_rules.hpp";text=anchor_source.read_text(encoding="utf8")
    block=re.search(r"enum class Kind\s*:[^{]+\{([^}]+)\}",text).group(1)
    selected={int(x) for x in re.findall(r"=\s*(\d+)",block)}
    cases=[];covered=set();anchor=[];empty=[]
    for cohort,group in refs.items():
        for case_id,reference in sorted(group.items()):
            path=stage/reference["path"]/case_id/"lineups.json";row=json.loads(path.read_bytes());item_ids=set();instances=0;gems=0;stored=0
            for side in ("player","opponent"):
                for item in row[side]["items"]:
                    instances+=1
                    # Match the bridge's first storage branch: no rule/metadata
                    # or gem requirement is consumed by a skipped stored entry.
                    # Recorder owner tags2/4 denote the two storage containers;
                    # prepared Packed inputs expose the explicit storage bit.
                    if item.get("storage") or item.get("owner_type") in (2,4):stored+=1;continue
                    item_ids.add(ids[item.get("name") or item["identifier"]])
                    for gem in item.get("gems",[]):
                        if gem:
                            gems+=1;item_ids.add(ids[gem if isinstance(gem,str) else gem.get("name") or gem["identifier"]])
            covered.update(item_ids)
            cases.append({"cohort":cohort,"case_id":case_id,"reference_root":reference["path"],"lineups_path":rel(path),
                "lineups_sha256":sha(path),"seed":row.get("seed"),"round_id":row.get("round_id"),"phase":row.get("phase"),
                "top_level_instances":instances,"stored_entries_ignored":stored,"created_top_level_instances":instances-stored,
                "occupied_gem_instances":gems,"item_ids":sorted(item_ids),"item_names":[names[i] for i in sorted(item_ids)]})
            if not item_ids:empty.append(case_id)
            elif item_ids<=selected:anchor.append(case_id)
    if len(cases)!=2604 or {k:len(v) for k,v in refs.items()}!={"base":914,"expand":1690}:raise ValueError("fixed corpus differs")
    result={"schema_version":1,"status":"readonly_inventory_not_simulation_pass","runtime_raw_sha256":RUNTIME_SHA,
        "full_gate_path":"docs/validation/native_1_1_10_full_gate.json","full_gate_sha256":sha(ROOT/"docs/validation/native_1_1_10_full_gate.json"),
        "reference_index_source":rel(Path(proof.__file__)),"reference_index_source_sha256":sha(proof.__file__),
        "host_observed_plan":rel(reference_plan),"host_observed_plan_sha256":sha(reference_plan),
        "case_tables":{rel(stage/("native_shipping_full_"+cohort)/"fights.json"):sha(stage/("native_shipping_full_"+cohort)/"fights.json") for cohort in refs},
        "case_count":2604,"covered_item_count":len(covered),"stored_entries_ignored":sum(row["stored_entries_ignored"] for row in cases),
        "required_kind_policy":"Only non-storage top-level entries and all their valid gem names. Stored entries are skipped before any metadata/gem access,including dead payloads.",
        "uncovered_item_names":[names[i] for i in range(519) if i not in covered],
        "empty_inventory_cases":empty,"previous_stage0_rule_source_sha256":sha(anchor_source),"previous_stage0_item_ids":sorted(selected),
        "previous_stage0_nonempty_eligible_case_ids":anchor,"static_v1_case_passes":0,
        "eligibility_contract":"Select actual generated+implemented rule closure including inherited/callback/host effects; every item and gem in each case must be supported. Empty inventories are separate, never evidence of item coverage. Metadata existence/method count is not rule support; zero nonempty eligible cases must fail, never pass vacuously.",
        "cases":cases}
    return (json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf8")


def select_cases(support_path,inventory):
    """Rule-owner supplied closure only;metadata existence is not support."""
    support=json.loads(Path(support_path).read_bytes())
    if support.get("host_effects_closed") is not True or support.get("body_methods_closed") is not True:
        raise ValueError("rule support must explicitly close body+inherited/callback host effects")
    closed=set(support["closed_item_ids"])
    if not closed or any(type(x) is not int or not 0<=x<519 for x in closed):raise ValueError("invalid rule closure")
    data=json.loads(inventory);eligible=[];empty=[]
    for case in data["cases"]:
        if not case["item_ids"]:empty.append(case["case_id"])
        elif set(case["item_ids"])<=closed:eligible.append({"cohort":case["cohort"],"case_id":case["case_id"],"lineups_sha256":case["lineups_sha256"]})
    if not eligible:raise ValueError("zero nonempty full-case closure;not a passing Wave")
    return (json.dumps({"schema_version":1,"status":"candidate_case_selection_not_native_pass","support_path":rel(support_path),
        "support_sha256":sha(support_path),"inventory_sha256":hashlib.sha256(inventory).hexdigest(),"closed_item_ids":sorted(closed),
        "nonempty_eligible_case_count":len(eligible),"eligible_cases":eligible,"empty_cases_excluded_from_item_coverage":empty,
        "native_passed":0},ensure_ascii=False,indent=2)+"\n").encode("utf8")


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--corpus",action="store_true");parser.add_argument("--check",action="store_true");parser.add_argument("--support-map")
    args=parser.parse_args();files=build()
    if args.corpus:files["corpus_inventory.json"]=corpus_inventory()
    if args.support_map:
        inventory=files.get("corpus_inventory.json") or (OUT/"corpus_inventory.json").read_bytes()
        files["wave_selection.json"]=select_cases(args.support_map,inventory)
    for name,raw in files.items():
        path=OUT/name
        if args.check:
            if not path.exists() or path.read_bytes()!=raw:raise ValueError("generated bytes differ: "+name)
        else:path.write_bytes(raw)
    print(json.dumps({"generated_or_checked":{key:hashlib.sha256(value).hexdigest() for key,value in files.items()},"native_calls":0,"rules_passed_claimed":0}))


if __name__=="__main__":main()
