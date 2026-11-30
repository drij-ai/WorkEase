const mongoose = require('mongoose');
const loc = { lat: Number, lng: Number, distance: Number, verified: Boolean };
const schema = new mongoose.Schema({
  user: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  date: { type: String, required: true }, // YYYY-MM-DD (IST)
  punchIn: Date,
  punchOut: Date,
  inLocation: loc,
  outLocation: loc,
  hours: { type: Number, default: 0 },
}, { timestamps: true });
schema.index({ user: 1, date: 1 });
module.exports = mongoose.model('Attendance', schema);
