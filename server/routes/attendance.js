const router = require('express').Router();
const Attendance = require('../models/Attendance');
const haversine = require('../utils/haversine');
const { protect, adminOnly } = require('../middleware/auth');

const today = () => new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });

// Punch in / punch out with server-side geofence check
router.post('/punch', protect, async (req, res) => {
  const { lat, lng } = req.body;
  if (typeof lat !== 'number' || typeof lng !== 'number')
    return res.status(400).json({ message: 'Location required' });

  const distance = Math.round(haversine(lat, lng, +process.env.OFFICE_LAT, +process.env.OFFICE_LNG));
  const radius = +process.env.OFFICE_RADIUS;
  if (distance > radius)
    return res.status(403).json({ message: `You are ${distance} m from office. Allowed: ${radius} m.`, distance });

  const location = { lat, lng, distance, verified: true };
  const open = await Attendance.findOne({ user: req.user._id, date: today(), punchOut: null });
  if (!open) {
    const rec = await Attendance.create({ user: req.user._id, date: today(), punchIn: new Date(), inLocation: location });
    return res.json({ action: 'punch-in', record: rec });
  }
  open.punchOut = new Date();
  open.outLocation = location;
  open.hours = Math.round(((open.punchOut - open.punchIn) / 36e5) * 100) / 100;
  await open.save();
  res.json({ action: 'punch-out', record: open });
});

router.get('/my', protect, async (req, res) => {
  res.json(await Attendance.find({ user: req.user._id }).sort({ punchIn: -1 }).limit(60));
});

router.get('/live', protect, adminOnly, async (req, res) => {
  res.json(await Attendance.find({ date: today() }).populate('user', 'name email').sort({ punchIn: -1 }));
});

module.exports = router;
