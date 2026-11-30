const mongoose = require('mongoose');
const userSchema = new mongoose.Schema({
  name: { type: String, required: true },
  email: { type: String, required: true, unique: true, lowercase: true },
  password: { type: String, required: true },
  role: { type: String, enum: ['admin', 'employee'], default: 'employee' },
  hourlyRate: { type: Number, default: 0 },
  breakMinutes: { type: Number, default: 60 }, // auto break deduction per working day
  isActive: { type: Boolean, default: true },
  credentials: [{ id: String, publicKey: String, counter: Number }], // WebAuthn
  currentChallenge: String,
}, { timestamps: true });
module.exports = mongoose.model('User', userSchema);
