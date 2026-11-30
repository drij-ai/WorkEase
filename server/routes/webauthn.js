const router = require('express').Router();
const {
  generateRegistrationOptions, verifyRegistrationResponse,
  generateAuthenticationOptions, verifyAuthenticationResponse,
} = require('@simplewebauthn/server');
const User = require('../models/User');
const issue = require('../utils/token');
const { protect } = require('../middleware/auth');

const rpID = () => process.env.RP_ID;
const origin = () => process.env.CLIENT_URL;

// ---- Register fingerprint / face (logged-in user) ----
router.post('/register/options', protect, async (req, res) => {
  const u = req.user;
  const options = await generateRegistrationOptions({
    rpName: 'WorkEase', rpID: rpID(), userName: u.email,
    userID: new TextEncoder().encode(u.id),
    excludeCredentials: u.credentials.map((c) => ({ id: c.id })),
    authenticatorSelection: { authenticatorAttachment: 'platform', userVerification: 'required', residentKey: 'preferred' },
  });
  u.currentChallenge = options.challenge;
  await u.save();
  res.json(options);
});

router.post('/register/verify', protect, async (req, res) => {
  const u = req.user;
  try {
    const v = await verifyRegistrationResponse({
      response: req.body, expectedChallenge: u.currentChallenge,
      expectedOrigin: origin(), expectedRPID: rpID(), requireUserVerification: true,
    });
    if (!v.verified) return res.status(400).json({ message: 'Verification failed' });
    const { id, publicKey, counter } = v.registrationInfo.credential;
    u.credentials.push({ id, publicKey: Buffer.from(publicKey).toString('base64url'), counter });
    u.currentChallenge = undefined;
    await u.save();
    res.json({ verified: true });
  } catch (e) { res.status(400).json({ message: e.message }); }
});

// ---- Passwordless login ----
router.post('/login/options', async (req, res) => {
  const u = await User.findOne({ email: (req.body.email || '').toLowerCase() });
  if (!u || !u.credentials.length) return res.status(400).json({ message: 'No biometric registered for this email' });
  const options = await generateAuthenticationOptions({
    rpID: rpID(), userVerification: 'required',
    allowCredentials: u.credentials.map((c) => ({ id: c.id })),
  });
  u.currentChallenge = options.challenge;
  await u.save();
  res.json(options);
});

router.post('/login/verify', async (req, res) => {
  const { email, response } = req.body;
  const u = await User.findOne({ email: (email || '').toLowerCase() });
  const cred = u && u.credentials.find((c) => c.id === response.id);
  if (!cred) return res.status(400).json({ message: 'Credential not found' });
  if (!u.isActive) return res.status(403).json({ message: 'Account deactivated' });
  try {
    const v = await verifyAuthenticationResponse({
      response, expectedChallenge: u.currentChallenge,
      expectedOrigin: origin(), expectedRPID: rpID(), requireUserVerification: true,
      credential: { id: cred.id, publicKey: new Uint8Array(Buffer.from(cred.publicKey, 'base64url')), counter: cred.counter },
    });
    if (!v.verified) return res.status(400).json({ message: 'Verification failed' });
    cred.counter = v.authenticationInfo.newCounter;
    u.currentChallenge = undefined;
    await u.save();
    res.json(issue(u));
  } catch (e) { res.status(400).json({ message: e.message }); }
});

module.exports = router;
