import test from "node:test";
import assert from "node:assert/strict";
import { evaluateTeamSynergy, validateSynergyEvidence } from "../src/draft/synergy.js";

const draft={map:"Example Map",mode:"Gem Grab",userTeam:"user",picks:[
 {step:1,team:"user",brawler:"Chester"},
 {step:2,team:"opponent",brawler:"colt"},
 {step:3,team:"opponent",brawler:"gus"},
 {step:4,team:"user",brawler:"frank"},
 {step:5,team:"user",brawler:"stu"},
 {step:6,team:"opponent",brawler:"bull"}
]};
function ev(a,b,value,id="S") { return {
 evidence_id:`${id}-${a}-${b}`,map:"Example Map",mode:"Gem Grab",
 brawler_a:a,brawler_b:b,advantage:value,status:"active",scope:"ranked",
 confidence:"verified",source_name:"Synthetic fixture",source_url:"https://example.com/synergy",
 retrieved_at:"2026-12-20T00:00:00Z",rationale:"Synthetic test only; not a real synergy claim."
};}

test("validates synergy evidence provenance and value bounds",()=>{
 assert.equal(validateSynergyEvidence(ev("Chester","frank",1)).valid,true);
 assert.equal(validateSynergyEvidence({...ev("Chester","frank",1),advantage:3}).valid,false);
 assert.equal(validateSynergyEvidence({...ev("Chester","frank",1),scope:"professional_esports"}).valid,false);
});
test("scores only when all three unique team pairs have verified evidence",()=>{
 const r=evaluateTeamSynergy(draft,[ev("Chester","frank",2),ev("Chester","stu",1),ev("frank","stu",-1)]);
 assert.equal(r.status,"scored"); assert.equal(r.covered_pairs,3); assert.equal(r.score,3.33);
});
test("pair lookup is order-independent",()=>{
 const r=evaluateTeamSynergy(draft,[ev("frank","Chester",1),ev("stu","Chester",1),ev("stu","frank",1)]);
 assert.equal(r.status,"scored"); assert.equal(r.score,5);
});
test("withholds score when any synergy pair is missing",()=>{
 const r=evaluateTeamSynergy(draft,[ev("Chester","frank",1),ev("Chester","stu",1)]);
 assert.equal(r.status,"insufficient_synergy_data"); assert.equal(r.score,null);
});
test("detects contradictory verified evidence",()=>{
 const r=evaluateTeamSynergy(draft,[ev("Chester","frank",1,"A"),ev("frank","Chester",-1,"B"),ev("Chester","stu",1),ev("frank","stu",1)]);
 assert.equal(r.status,"conflict"); assert.equal(r.score,null); assert.equal(r.conflicts.length,1);
});
test("ignores evidence for another map or mode",()=>{
 const r=evaluateTeamSynergy(draft,[{...ev("Chester","frank",1),map:"Other"}, {...ev("Chester","stu",1),mode:"Knockout"}]);
 assert.equal(r.status,"insufficient_synergy_data");
});
test("rejects a team without exactly three distinct picks",()=>{
 const r=evaluateTeamSynergy({...draft,picks:draft.picks.slice(0,4)},[]);
 assert.equal(r.status,"invalid_team"); assert.equal(r.score,null);
});
test("never merges synergy score into matchup score implicitly",()=>{
 const r=evaluateTeamSynergy(draft,[ev("Chester","frank",1),ev("Chester","stu",1),ev("frank","stu",1)]);
 assert.ok(r.rationale.some(x=>x.includes("separate synergy component")));
});

test("requires exact map and mode context", () => {
  const result = evaluateTeamSynergy({ ...draft, map: "" }, []);
  assert.equal(result.status, "invalid_input");
  assert.equal(result.score, null);
});
