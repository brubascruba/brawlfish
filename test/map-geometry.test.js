import test from "node:test";
import assert from "node:assert/strict";
import { analyzeMapGeometry, validateMapGeometryProfile } from "../src/draft/map-geometry.js";

const geometry={
  open_sightlines:3,
  wall_density:1,
  bush_density:2,
  water_barriers:0,
  choke_points:2,
  destructible_cover:1,
  lane_structure:"open"
};
const profile=(overrides={})=>({
  profile_id:"MAP-001",
  map:"Example Map",
  mode:"Gem Grab",
  scope:"game_reference",
  confidence:"verified",
  status:"active",
  geometry:{...geometry},
  source_name:"Synthetic fixture",
  source_url:"https://example.com/map",
  retrieved_at:"2026-12-20T00:00:00Z",
  ...overrides
});
const draft={map:"Example Map",mode:"Gem Grab"};

test("validates a fully sourced map geometry profile",()=>{
  assert.equal(validateMapGeometryProfile(profile()).valid,true);
});
test("rejects invalid feature levels and non-game-reference scope",()=>{
  const result=validateMapGeometryProfile(profile({geometry:{...geometry,wall_density:4},scope:"ranked"}));
  assert.equal(result.valid,false);
  assert.ok(result.errors.length>=2);
});
test("returns descriptive geometry for exact map and mode",()=>{
  const result=analyzeMapGeometry(draft,[profile()]);
  assert.equal(result.status,"available");
  assert.equal(result.map_context.geometry.open_sightlines,3);
  assert.ok(result.map_context.observations.some(x=>x.includes("open sightlines")));
  assert.equal("score" in result,false);
});
test("does not use a profile from another map or mode",()=>{
  const result=analyzeMapGeometry(draft,[profile({map:"Other Map"}),profile({mode:"Knockout"})]);
  assert.equal(result.status,"insufficient_map_data");
});
test("withholds context when verified sources conflict",()=>{
  const other=profile({profile_id:"MAP-002",source_name:"Second synthetic fixture",geometry:{...geometry,wall_density:3}});
  const result=analyzeMapGeometry(draft,[profile(),other]);
  assert.equal(result.status,"conflict");
  assert.equal(result.map_context,null);
});
test("ignores unverified and inactive profiles",()=>{
  const result=analyzeMapGeometry(draft,[profile({confidence:"partial"}),profile({profile_id:"MAP-002",status:"inactive"})]);
  assert.equal(result.status,"insufficient_map_data");
});
test("rejects missing map or mode",()=>{
  assert.equal(analyzeMapGeometry({map:"",mode:"Gem Grab"},[]).status,"invalid_input");
});
test("reports source provenance with the result",()=>{
  const result=analyzeMapGeometry(draft,[profile()]);
  assert.equal(result.sources[0].source_name,"Synthetic fixture");
  assert.equal(result.sources[0].source_url,"https://example.com/map");
});
