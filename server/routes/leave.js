const router = require('express').Router();
const Leave = require('../models/Leave');
const { protect, adminOnly } = require('../middleware/auth');

router.post('/', protect, async (req, res) => {
  const { fromDate, toDate, type, reason } = req.body;
  if (!fromDate || !toDate || toDate < fromDate) return res.status(400).json({ message: 'Invalid dates' });
  res.status(201).json(await Leave.create({ user: req.user._id, fromDate, toDate, type, reason }));
});

router.get('/my', protect, async (req, res) => {
  res.json(await Leave.find({ user: req.user._id }).sort({ createdAt: -1 }));
});

router.get('/', protect, adminOnly, async (req, res) => {
  res.json(await Leave.find().populate('user', 'name email').sort({ createdAt: -1 }));
});

router.patch('/:id', protect, adminOnly, async (req, res) => {
  if (!['Approved', 'Rejected'].includes(req.body.status)) return res.status(400).json({ message: 'Invalid status' });
  res.json(await Leave.findByIdAndUpdate(req.params.id, { status: req.body.status }, { new: true }));
});

module.exports = router;
