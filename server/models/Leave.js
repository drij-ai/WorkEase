const mongoose = require('mongoose');
module.exports = mongoose.model('Leave', new mongoose.Schema({
  user: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  fromDate: { type: String, required: true },
  toDate: { type: String, required: true },
  type: { type: String, enum: ['Paid', 'Unpaid'], default: 'Paid' },
  reason: String,
  status: { type: String, enum: ['Pending', 'Approved', 'Rejected'], default: 'Pending' },
}, { timestamps: true }));
