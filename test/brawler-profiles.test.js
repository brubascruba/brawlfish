import test from "node:test";
import assert from "node:assert/strict";
import { analyzeBrawlerProfiles, validateBrawlerProfile } from "../src/draft/brawler-profiles.js";

const trait=(name,value,overrides={})=>({
  trait:name,value,source_name:"Synthetic fixture",source_url:"https://example.com/reference",
  retrieved_at:"2026-12-20T00:00:00Z",scope:"game_reference",confidence:"verified",status:"active",
  ...overrides
});
const profile=(brawler="Chester",traits=[trait("range_class","medium")],overrides={})=>({
  profile_id:`PROFILE-${brawler}`,brawler,traits,...overrides
});
const draft={picks:[
 {step:1,team:"user",brawler:"Chester"},
 {step:2,team:"opponent",brawler:"Colt"},
 {step:3,team:"opponent",brawler:"Gus"},
 {step:4,team:"user",brawler:"Frank"},
 {step:5,team:"user",brawler:"Stu"},
 {step:6,team:"opponent",brawler:"Bull"}
]};

test("accepts a profile with verified trait-level provenance",()=>{
 assert.equal(validateBrawlerProfile(profile()).valid,true);
});
test("rejects unknown traits, invalid values, and missing provenance",()=>{
 const result=validateBrawlerProfile(profile("Chester",[
  trait("range_class","teleport"),trait("made_up","high"),trait("mobility","high",{source_url:"http://example.com"})
 ]));
 assert.equal(result.valid,false);
 assert.ok(result.errors.length>=3);
});
test("requires active verified evidence",()=>{
 assert.equal(validateBrawlerProfile(profile("Chester",[trait("mobility","high",{confidence:"partial"})])).valid,false);
 assert.equal(validateBrawlerProfile(profile("Chester",[trait("mobility","high",{status:"inactive"})])).valid,false);
});
test("rejects duplicate trait entries within one profile",()=>{
 assert.equal(validateBrawlerProfile(profile("Chester",[trait("mobility","high"),trait("mobility","low")])).valid,false);
});
test("returns descriptive traits for exact picked brawlers without a score",()=>{
 const result=analyzeBrawlerProfiles(draft,[profile()]);
 assert.equal(result.status,"partial");
 assert.equal(result.brawlers[0].traits.range_class.value,"medium");
 assert.equal("score" in result,false);
 assert.equal(result.brawlers[1].status,"missing_profile");
});
test("detects conflicting verified trait values across sources",()=>{
 const result=analyzeBrawlerProfiles(draft,[
  profile("Chester",[trait("mobility","high")]),
  profile("Chester",[trait("mobility","low",{source_name:"Second synthetic fixture"})])
 ]);
 assert.equal(result.status,"conflict");
 assert.equal(result.conflicts[0].trait,"mobility");
});
test("ignores invalid and unverified profile records",()=>{
 const result=analyzeBrawlerProfiles(draft,[
  profile("Chester",[trait("range_class","medium",{confidence:"partial"})])
 ]);
 assert.equal(result.brawlers[0].status,"missing_profile");
});
test("requires six named picks for context",()=>{
 const result=analyzeBrawlerProfiles({...draft,picks:draft.picks.slice(0,5)},[]);
 assert.equal(result.status,"invalid_draft_context");
});
test("rejects malformed input",()=>{
 assert.equal(analyzeBrawlerProfiles(null,[]).status,"invalid_input");
 assert.equal(analyzeBrawlerProfiles(draft,{}).status,"invalid_input");
});
