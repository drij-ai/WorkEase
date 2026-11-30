import { useEffect, useState } from 'react';
import { startRegistration } from '@simplewebauthn/browser';
import api, { errMsg } from '../api';

const fmt = (d) => (d ? new Date(d).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '—');
const thisMonth = () => new Date().toISOString().slice(0, 7);

export default function EmployeeDashboard() {
  const [records, setRecords] = useState([]);
  const [leaves, setLeaves] = useState([]);
  const [pay, setPay] = useState(null);
  const [month, setMonth] = useState(thisMonth());
  const [msg, setMsg] = useState('');
  const [leave, setLeave] = useState({ fromDate: '', toDate: '', type: 'Paid', reason: '' });

  const load = async () => {
    setRecords((await api.get('/attendance/my')).data);
    setLeaves((await api.get('/leaves/my')).data);
    setPay((await api.get('/payroll/my?month=' + month)).data);
  };
  useEffect(() => { load(); }, [month]);

  const open = records.find((r) => !r.punchOut);

  const punch = () => {
    setMsg('Getting your location…');
    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        try {
          const { data } = await api.post('/attendance/punch', { lat: coords.latitude, lng: coords.longitude });
          setMsg(data.action === 'punch-in' ? 'Punched in' : 'Punched out'); load();
        } catch (e) { setMsg(errMsg(e)); }
      },
      () => setMsg('Allow location access to mark attendance'),
      { enableHighAccuracy: true, timeout: 15000 }
    );
  };

  const applyLeave = async (e) => {
    e.preventDefault();
    try { await api.post('/leaves', leave); setLeave({ fromDate: '', toDate: '', type: 'Paid', reason: '' }); load(); }
    catch (err) { setMsg(errMsg(err)); }
  };

  const enableBiometric = async () => {
    try {
      const { data: options } = await api.post('/webauthn/register/options');
      const response = await startRegistration({ optionsJSON: options });
      await api.post('/webauthn/register/verify', response);
      setMsg('Fingerprint / face login enabled');
    } catch (e) { setMsg(errMsg(e)); }
  };

  return (
    <div className="grid">
      <section className="panel">
        <h2>Attendance</h2>
        <button onClick={punch}>{open ? 'Punch out' : 'Punch in'}</button>
        <button className="ghost" onClick={enableBiometric}>Enable fingerprint / face login</button>
        {msg && <p className="note">{msg}</p>}
        <table>
          <thead><tr><th>Date</th><th>In</th><th>Out</th><th>Hours</th></tr></thead>
          <tbody>{records.map((r) => (
            <tr key={r._id}><td>{r.date}</td><td>{fmt(r.punchIn)}</td><td>{fmt(r.punchOut)}</td><td>{r.hours}</td></tr>
          ))}</tbody>
        </table>
      </section>

      <section className="panel">
        <h2>Salary</h2>
        <input type="month" value={month} onChange={(e) => setMonth(e.target.value)} />
        {pay && (
          <dl>
            <dt>Hours worked (after break)</dt><dd>{pay.workedHours} h</dd>
            <dt>Break deducted</dt><dd>{pay.breakHours} h</dd>
            <dt>Rate</dt><dd>₹{pay.rate}/h</dd>
            <dt>Earned</dt><dd>₹{pay.earned}</dd>
            <dt>Paid leave ({pay.paidLeaveDays} d)</dt><dd>₹{pay.paidLeavePay}</dd>
            <dt>Unpaid leave ({pay.unpaidLeaveDays} d)</dt><dd>−₹{pay.leaveDeduction} not paid</dd>
            <dt><strong>Net salary</strong></dt><dd><strong>₹{pay.netSalary}</strong></dd>
          </dl>
        )}
      </section>

      <section className="panel">
        <h2>Leave</h2>
        <form onSubmit={applyLeave} className="row">
          <input type="date" value={leave.fromDate} onChange={(e) => setLeave({ ...leave, fromDate: e.target.value })} required />
          <input type="date" value={leave.toDate} onChange={(e) => setLeave({ ...leave, toDate: e.target.value })} required />
          <select value={leave.type} onChange={(e) => setLeave({ ...leave, type: e.target.value })}>
            <option>Paid</option><option>Unpaid</option>
          </select>
          <input placeholder="Reason" value={leave.reason} onChange={(e) => setLeave({ ...leave, reason: e.target.value })} />
          <button>Apply for leave</button>
        </form>
        <table>
          <thead><tr><th>From</th><th>To</th><th>Type</th><th>Status</th></tr></thead>
          <tbody>{leaves.map((l) => (
            <tr key={l._id}><td>{l.fromDate}</td><td>{l.toDate}</td><td>{l.type}</td>
              <td><span className={'tag ' + l.status}>{l.status}</span></td></tr>
          ))}</tbody>
        </table>
      </section>
    </div>
  );
}
