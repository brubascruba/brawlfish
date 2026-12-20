import test from "node:test";
import assert from "node:assert/strict";
import { analyzeMapFit, validateMapFitRule } from "../src/draft/map-fit.js";

const mapGeometry={status:"available",map_context:{map:"Example Map",mode:"Gem Grab",geometry:{
  open_sightlines:3,wall_density:1,bush_density:2,water_barriers:0,choke_points:2,destructible_cover:1
}}};
const draftContext={map:"Example Map",mode:"Gem Grab"};
const brawlerContext={status:"partial",brawlers:[
  {brawler:"Chester",traits:{range_class:{value:"long"}}},
  {brawler:"Colt",traits:{wall_interaction:{value:"breaks_walls"}}},
  {brawler:"Gus",traits:{}}
]};
const rule=(overrides={})=>({
  rule_id:"FIT-001",trait:"range_class",trait_value:"long",
  geometry_feature:"open_sightlines",geometry_level:3,
  effect:"supports",rationale:"Synthetic test rule only.",
  scope:"expert_review",confidence:"verified",status:"active",
  source_name:"Synthetic fixture",source_url:"https://example.com/review",
  retrieved_at:"2026-12-20T00:00:00Z",...overrides
});

test("validates a fully sourced reviewed interaction rule",()=>{
  assert.equal(validateMapFitRule(rule()).valid,true);
});
test("rejects unsupported conditions and unreviewed rules",()=>{
  const result=validateMapFitRule(rule({geometry_level:4,scope:"game_reference",confidence:"partial"}));
  assert.equal(result.valid,false);
  assert.ok(result.errors.length>=3);
});
test("matches only exact trait values and geometry levels",()=>{
  const result=analyzeMapFit({map:"Example Map",mode:"Gem Grab"},mapGeometry,brawlerContext,[rule()]);
  assert.equal(result.status,"partial");
  assert.equal(result.map_fit[0].findings[0].effect,"supports");
  assert.equal(result.map_fit[1].status,"no_reviewed_interaction_rule");
});
test("does not apply rules to a different geometry level",()=>{
  const result=analyzeMapFit(draftContext,mapGeometry,brawlerContext,[rule({geometry_level:2})]);
  assert.equal(result.status,"no_reviewed_rules");
});
test("withholds map fit when geometry is missing or conflicting",()=>{
  assert.equal(analyzeMapFit({}, {status:"insufficient_map_data"},brawlerContext,[rule()]).status,"insufficient_context");
  assert.equal(analyzeMapFit({}, {status:"conflict"},brawlerContext,[rule()]).status,"insufficient_context");
});
test("detects contradictory reviewed effects for the same condition",()=>{
  const result=analyzeMapFit(draftContext,mapGeometry,brawlerContext,[
    rule(),rule({rule_id:"FIT-002",effect:"constrains",source_name:"Second synthetic fixture"})
  ]);
  assert.equal(result.status,"conflict");
  assert.equal(result.conflicts[0].brawler,"Chester");
  assert.equal(result.map_fit[0].findings.length,0);
});
test("does not emit a numeric score or rank",()=>{
  const result=analyzeMapFit(draftContext,mapGeometry,brawlerContext,[rule()]);
  assert.equal("score" in result,false);
  assert.equal("ranked_picks" in result,false);
});
test("rejects malformed inputs",()=>{
  assert.equal(analyzeMapFit(null,mapGeometry,brawlerContext,[]).status,"invalid_input");
  assert.equal(analyzeMapFit({},mapGeometry,{},[]).status,"insufficient_context");
});

test("rejects trait names and values outside the brawler profile schema",()=>{
  assert.equal(validateMapFitRule(rule({trait:"unknown_trait"})).valid,false);
  assert.equal(validateMapFitRule(rule({trait:"range_class",trait_value:"teleport"})).valid,false);
});
test("rejects geometry supplied for a different map or mode",()=>{
  const otherMap={...mapGeometry,map_context:{...mapGeometry.map_context,map:"Different Map"}};
  const result=analyzeMapFit({map:"Example Map",mode:"Gem Grab"},otherMap,brawlerContext,[rule()]);
  assert.equal(result.status,"insufficient_context");
});