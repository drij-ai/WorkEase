const router = require('express').Router();
const bcrypt = require('bcryptjs');
const User = require('../models/User');
const issue = require('../utils/token');
const { protect } = require('../middleware/auth');

router.post('/login', async (req, res) => {
  const { email, password } = req.body;
  const user = await User.findOne({ email: (email || '').toLowerCase() });
  if (!user || !(await bcrypt.compare(password || '', user.password)))
    return res.status(400).json({ message: 'Invalid email or password' });
  if (!user.isActive) return res.status(403).json({ message: 'Account deactivated' });
  res.json(issue(user));
});

router.get('/me', protect, (req, res) => res.json(issue(req.user).user));
module.exports = router;
