const REQUIRED = ["evidence_id","map","mode","brawler_a","brawler_b","source_name","source_url","retrieved_at","rationale"];

export function validateSynergyEvidence(record) {
  const errors = [];
  if (!record || typeof record !== "object" || Array.isArray(record)) {
    return { valid: false, errors: ["Synergy evidence must be an object."] };
  }
  for (const field of REQUIRED) {
    if (typeof record[field] !== "string" || record[field].trim() === "") {
      errors.push(`${field} is required and must be a non-empty string.`);
    }
  }
  if (record.brawler_a === record.brawler_b) errors.push("A brawler cannot form a synergy pair with itself.");
  if (!Number.isFinite(record.advantage) || record.advantage < -2 || record.advantage > 2) {
    errors.push("advantage must be a number from -2 to +2, from the user's team perspective.");
  }
  if (record.scope !== "ranked") errors.push('scope must be "ranked"; professional results are not Ranked synergy evidence.');
  if (!["verified","partial","unverified"].includes(record.confidence)) errors.push("confidence must be verified, partial, or unverified.");
  if (record.status !== "active") errors.push('Only records with status "active" may be used.');
  if (typeof record.source_url === "string" && !/^https:\/\//.test(record.source_url)) errors.push("source_url must use HTTPS.");
  if (typeof record.retrieved_at === "string" && Number.isNaN(Date.parse(record.retrieved_at))) errors.push("retrieved_at must be a valid date/time.");
  return { valid: errors.length === 0, errors };
}

function pairKey(a,b) { return [a,b].sort((x,y)=>x.localeCompare(y)).join("::"); }

/**
 * Evaluate only pairwise synergy among the user's three selected brawlers.
 * No inferred score is returned unless all three unique pairs are covered.
 */
export function evaluateTeamSynergy(draft, evidenceRecords = []) {
  if (!draft || typeof draft !== "object" || !Array.isArray(draft.picks) ||
      !["user","opponent"].includes(draft.userTeam) || !Array.isArray(evidenceRecords) ||
      typeof draft.map !== "string" || !draft.map.trim() ||
      typeof draft.mode !== "string" || !draft.mode.trim()) {
    return { status:"invalid_input", score:null, expected_pairs:0, covered_pairs:0, pairs:[], conflicts:[], errors:["A draft, userTeam, picks, and evidence array are required."] };
  }
  const userPicks = draft.picks.filter(p => p && p.team === draft.userTeam).map(p=>p.brawler);
  if (userPicks.length !== 3 || userPicks.some(x=>typeof x!=="string" || !x.trim()) || new Set(userPicks).size!==3) {
    return { status:"invalid_team", score:null, expected_pairs:3, covered_pairs:0, pairs:[], conflicts:[], errors:["Exactly three distinct user-team picks are required for pairwise synergy evaluation."] };
  }
  const pairs = [];
  const conflicts = [];
  for(let i=0;i<userPicks.length;i++) for(let j=i+1;j<userPicks.length;j++) {
    const a=userPicks[i], b=userPicks[j], key=pairKey(a,b);
    const matching=evidenceRecords.filter(r=>r && r.map===draft.map && r.mode===draft.mode &&
      typeof r.brawler_a==="string" && typeof r.brawler_b==="string" && pairKey(r.brawler_a,r.brawler_b)===key);
    const valid=matching.filter(r=>{const v=validateSynergyEvidence(r);return v.valid && r.confidence==="verified";});
    const values=[...new Set(valid.map(r=>r.advantage))];
    if(values.length===1) pairs.push({brawlers:[a,b],advantage:values[0],evidence:valid.filter(r=>r.advantage===values[0]).map(r=>({evidence_id:r.evidence_id,source_name:r.source_name,source_url:r.source_url}))});
    else if(values.length>1) conflicts.push({brawlers:[a,b],advantages:values.sort((x,y)=>x-y)});
  }
  const complete=pairs.length===3 && conflicts.length===0;
  const score=complete?Math.round((pairs.reduce((s,p)=>s+p.advantage,0)/3)*500)/100:null;
  return {
    status:complete?"scored":conflicts.length?"conflict":"insufficient_synergy_data",
    score,
    scale:[-10,10],
    expected_pairs:3,
    covered_pairs:pairs.length,
    pairs,
    conflicts,
    rationale:complete
      ? ["All three within-team pairs have one unambiguous verified Ranked synergy value.","This is a separate synergy component; do not add it to matchup score without a calibrated combined model."]
      : ["Synergy score is withheld until all three within-team pairs have verified Ranked evidence with no conflicts."]
  };
}
