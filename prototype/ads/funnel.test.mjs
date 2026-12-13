import {test} from 'node:test';
import assert from 'node:assert/strict';
import {summarizeCampaign} from './funnel.mjs';
const s = {campaignId:'fixture-1', date:'2026-12-01', amountPaise:20000};
const lead = {id:'L1',campaignId:s.campaignId,date:s.date,attribution:'verified',qualified:true};
const enrollment = {id:'E1',leadId:'L1',studentId:'S1',confirmed:true,date:'2026-12-02'};
const paid = {allocationId:'A1',enrollmentId:'E1',verified:true,date:'2026-12-02',amountPaise:500000};
const sample = {campaignId:s.campaignId,from:s.date,to:'2026-12-02',asOf:'2026-12-03',spend:[s],leads:[lead],enrollments:[enrollment],receipts:[paid]};
test('attributes verified fees to the campaign cohort and computes cost',()=>{
  assert.deepEqual(summarizeCampaign(sample),{spendPaise:20000,leadCount:1,qualified:1,enrolledStudents:1,verifiedFeeReceiptsPaise:500000,costPerLeadPaise:20000,costPerQualifiedLeadPaise:20000,costPerEnrolledStudentPaise:20000});
});
test('replays and second enrollment for one student do not inflate student or receipt counts',()=>{
  const r=summarizeCampaign({...sample,spend:[s,s],leads:[lead,lead],enrollments:[enrollment,{...enrollment,id:'E2'}],receipts:[paid,paid]});
  assert.equal(r.leadCount,1); assert.equal(r.enrolledStudents,1); assert.equal(r.verifiedFeeReceiptsPaise,500000);
});
test('unverified attribution, unverified receipts and future confirmations are excluded',()=>{
  const r=summarizeCampaign({...sample,leads:[lead,{...lead,id:'L2',attribution:'unknown'}],enrollments:[enrollment,{...enrollment,id:'E3',date:'2026-12-04',studentId:'S4'}],receipts:[{...paid,verified:false}]});
  assert.equal(r.leadCount,1); assert.equal(r.enrolledStudents,1); assert.equal(r.verifiedFeeReceiptsPaise,0);
});
test('missing spend does not imply zero and zero denominators are unavailable',()=>{
  assert.equal(summarizeCampaign({...sample,spend:[]}).costPerLeadPaise,null);
  assert.equal(summarizeCampaign({...sample,leads:[]}).costPerEnrolledStudentPaise,null);
});
test('conflicting duplicates are rejected instead of silently replacing data',()=>{
  assert.throws(()=>summarizeCampaign({...sample,spend:[s,{...s,amountPaise:42}]}),/Conflicting/);
});
