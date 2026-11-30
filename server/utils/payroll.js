const Attendance = require('../models/Attendance');
const Leave = require('../models/Leave');
const STD = Number(process.env.STANDARD_DAY_HOURS || 8);
const r2 = (n) => Math.round(n * 100) / 100;

// month = 'YYYY-MM'
module.exports = async (user, month) => {
  const records = await Attendance.find({ user: user._id, date: new RegExp('^' + month), punchOut: { $ne: null } });
  let rawHours = 0, breakHours = 0;
  records.forEach((a) => {
    rawHours += a.hours;
    // break deducted only on days longer than break + 1h
    if (a.hours > user.breakMinutes / 60 + 1) breakHours += user.breakMinutes / 60;
  });
  const workedHours = rawHours - breakHours;

  const leaves = await Leave.find({ user: user._id, status: 'Approved' });
  let paidDays = 0, unpaidDays = 0;
  leaves.forEach((l) => {
    for (let d = new Date(l.fromDate); d <= new Date(l.toDate); d.setDate(d.getDate() + 1)) {
      if (d.toISOString().slice(0, 7) !== month) continue;
      l.type === 'Paid' ? paidDays++ : unpaidDays++;
    }
  });

  const rate = user.hourlyRate;
  const earned = workedHours * rate;
  const paidLeavePay = paidDays * STD * rate;
  const leaveDeduction = unpaidDays * STD * rate; // value of unpaid leave days (not paid)
  return {
    userId: user._id, name: user.name, month, rate,
    daysWorked: records.length,
    rawHours: r2(rawHours), breakHours: r2(breakHours), workedHours: r2(workedHours),
    paidLeaveDays: paidDays, unpaidLeaveDays: unpaidDays,
    earned: r2(earned), paidLeavePay: r2(paidLeavePay), leaveDeduction: r2(leaveDeduction),
    netSalary: r2(earned + paidLeavePay),
  };
};
