// Offline pilot. No network, ad writes, payments or student contact.
export function summarizeCampaign({campaignId, from, to, asOf, spend, leads, enrollments, receipts}) {
  if (!campaignId || !(from < to) || to > asOf) throw new Error('Invalid campaign or dates');
  const unique = (rows, key) => {
    const map = new Map();
    for (const row of rows) {
      const id = key(row);
      if (!id) throw new Error('Missing record identity');
      if (map.has(id) && JSON.stringify(map.get(id)) !== JSON.stringify(row))
        throw new Error('Conflicting records for one identity');
      map.set(id, row);
    }
    return [...map.values()];
  };
  const money = n => {
    if (!Number.isSafeInteger(n) || n < 0) throw new Error('Invalid INR paise');
    return n;
  };
  const sum = rows => rows.reduce((n, v) => money(n + money(v.amountPaise)), 0);
  const inWindow = date => date >= from && date < to;
  const scopedSpend = unique(spend.filter(x => x.campaignId === campaignId && inWindow(x.date)), x => x.date);
  const cohort = unique(leads.filter(x => x.campaignId === campaignId && x.attribution === 'verified' && inWindow(x.date)), x => x.id);
  const cohortIds = new Set(cohort.map(x => x.id));
  const confirmed = unique(enrollments.filter(x => cohortIds.has(x.leadId) && x.confirmed && x.date <= asOf), x => x.id);
  const enrollmentIds = new Set(confirmed.map(x => x.id));
  const verified = unique(receipts.filter(x => enrollmentIds.has(x.enrollmentId) && x.verified && x.date <= asOf), x => x.allocationId);
  const newStudents = new Set(confirmed.map(x => x.studentId)).size;
  const qualified = cohort.filter(l => l.qualified === true).length;
  // An absent reporting day is unknown, not zero. Require explicit daily rows.
  const days = (Date.parse(to) - Date.parse(from)) / 86400000;
  const spendPaise = Number.isInteger(days) && scopedSpend.length === days ? sum(scopedSpend) : null;
  const cost = count => spendPaise === null || !count ? null : Math.round(spendPaise / count);
  return {
    spendPaise, leadCount: cohort.length, qualified, enrolledStudents: newStudents,
    verifiedFeeReceiptsPaise: sum(verified), costPerLeadPaise: cost(cohort.length),
    costPerQualifiedLeadPaise: cost(qualified), costPerEnrolledStudentPaise: cost(newStudents),
  };
}
