require('dotenv').config();
const bcrypt = require('bcryptjs');
const connectDB = require('../config/db');
const User = require('../models/User');
(async () => {
  await connectDB();
  await User.deleteOne({ email: 'admin@workease.com' });
  await User.create({ name: 'Admin', email: 'admin@workease.com', role: 'admin', password: await bcrypt.hash('admin123', 10) });
  console.log('Admin created: admin@workease.com / admin123');
  process.exit(0);
})();
