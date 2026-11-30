const router = require('express').Router();
const User = require('../models/User');
const calc = require('../utils/payroll');
const { protect, adminOnly } = require('../middleware/auth');

const month = (q) => q || new Date().toISOString().slice(0, 7);

router.get('/my', protect, async (req, res) => res.json(await calc(req.user, month(req.query.month))));

router.get('/', protect, adminOnly, async (req, res) => {
  const users = await User.find({ role: 'employee', isActive: true });
  res.json(await Promise.all(users.map((u) => calc(u, month(req.query.month)))));
});

module.exports = router;
