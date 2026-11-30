const jwt = require('jsonwebtoken');
module.exports = (user) => ({
  token: jwt.sign({ id: user._id }, process.env.JWT_SECRET, { expiresIn: '7d' }),
  user: { id: user._id, name: user.name, email: user.email, role: user.role,
          hasBiometric: user.credentials.length > 0 },
});
