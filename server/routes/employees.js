const router = require('express').Router();
const bcrypt = require('bcryptjs');
const User = require('../models/User');
const { protect, adminOnly } = require('../middleware/auth');

router.use(protect, adminOnly);
const safe = '-password -credentials -currentChallenge';

router.get('/', async (req, res) => res.json(await User.find().select(safe).sort({ createdAt: -1 })));

router.post('/', async (req, res) => {
  try {
    const { name, email, password, role, hourlyRate, breakMinutes } = req.body;
    const u = await User.create({ name, email, role, hourlyRate, breakMinutes, password: await bcrypt.hash(password, 10) });
    res.status(201).json(await User.findById(u._id).select(safe));
  } catch (e) { res.status(400).json({ message: e.code === 11000 ? 'Email already exists' : e.message }); }
});

router.put('/:id', async (req, res) => {
  const { name, hourlyRate, breakMinutes, role, password } = req.body;
  const update = { name, hourlyRate, breakMinutes, role };
  if (password) update.password = await bcrypt.hash(password, 10);
  res.json(await User.findByIdAndUpdate(req.params.id, update, { new: true }).select(safe));
});

router.patch('/:id/toggle', async (req, res) => {
  const u = await User.findById(req.params.id);
  u.isActive = !u.isActive;
  await u.save();
  res.json({ id: u._id, isActive: u.isActive });
});

module.exports = router;
