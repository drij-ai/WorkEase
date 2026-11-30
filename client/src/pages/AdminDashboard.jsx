import { useEffect, useState } from 'react';
import api, { errMsg } from '../api';

const fmt = (d) => (d ? new Date(d).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '—');
const blank = { name: '', email: '', password: '', hourlyRate: 0, breakMinutes: 60, role: 'employee' };

export default function AdminDashboard() {
  const [tab, setTab] = useState('live');
  const [emps, setEmps] = useState([]);
  const [live, setLive] = useState([]);
  const [leaves, setLeaves] = useState([]);
  const [payroll, setPayroll] = useState([]);
  const [month, setMonth] = useState(new Date().toISOString().slice(0, 7));
  const [form, setForm] = useState(blank);
  const [err, setErr] = useState('');

  const load = async () => {
    setEmps((await api.get('/employees')).data);
    setLive((await api.get('/attendance/live')).data);
    setLeaves((await api.get('/leaves')).data);
    setPayroll((await api.get('/payroll?month=' + month)).data);
  };
  useEffect(() => { load(); }, [month]);
  useEffect(() => { // live monitoring refresh every 30s
    const t = setInterval(async () => setLive((await api.get('/attendance/live')).data), 30000);
    return () => clearInterval(t);
  }, []);

  const addEmp = async (e) => {
    e.preventDefault(); setErr('');
    try { await api.post('/employees', form); setForm(blank); load(); } catch (x) { setErr(errMsg(x)); }
  };
  const toggle = async (id) => { await api.patch(`/employees/${id}/toggle`); load(); };
  const editRate = async (u) => {
    const rate = prompt('New hourly rate (₹)', u.hourlyRate);
    if (rate !== null) { await api.put('/employees/' + u._id, { ...u, hourlyRate: Number(rate) }); load(); }
  };
  const decide = async (id, status) => { await api.patch('/leaves/' + id, { status }); load(); };

  return (
    <>
      <nav className="tabs">
        {[['live', 'Live attendance'], ['emps', 'Employees'], ['payroll', 'Payroll'], ['leaves', 'Leave requests']].map(([k, l]) => (
          <button key={k} className={tab === k ? '' : 'ghost'} onClick={() => setTab(k)}>{l}</button>
        ))}
      </nav>

      {tab === 'live' && (
        <section className="panel"><h2>Today</h2>
          <table><thead><tr><th>Employee</th><th>In</th><th>Out</th><th>Distance from office</th><th>Location</th></tr></thead>
            <tbody>{live.map((a) => (
              <tr key={a._id}><td>{a.user?.name}</td><td>{fmt(a.punchIn)}</td><td>{fmt(a.punchOut)}</td>
                <td>{a.inLocation?.distance} m</td>
                <td><span className={'tag ' + (a.inLocation?.verified ? 'Approved' : 'Rejected')}>{a.inLocation?.verified ? 'Verified' : 'Outside'}</span></td></tr>
            ))}</tbody></table>
          {!live.length && <p className="muted">No one has punched in yet today.</p>}
        </section>
      )}

      {tab === 'emps' && (
        <section className="panel"><h2>Employees</h2>
          <form onSubmit={addEmp} className="row">
            <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            <input type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
            <input type="password" placeholder="Password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
            <input type="number" placeholder="₹/hour" value={form.hourlyRate} onChange={(e) => setForm({ ...form, hourlyRate: +e.target.value })} />
            <input type="number" placeholder="Break (min)" value={form.breakMinutes} onChange={(e) => setForm({ ...form, breakMinutes: +e.target.value })} />
            <button>Add employee</button>
          </form>
          {err && <p className="err">{err}</p>}
          <table><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>₹/h</th><th>Status</th><th></th></tr></thead>
            <tbody>{emps.map((u) => (
              <tr key={u._id}><td>{u.name}</td><td>{u.email}</td><td>{u.role}</td><td>{u.hourlyRate}</td>
                <td><span className={'tag ' + (u.isActive ? 'Approved' : 'Rejected')}>{u.isActive ? 'Active' : 'Inactive'}</span></td>
                <td><button className="ghost" onClick={() => editRate(u)}>Edit rate</button>
                  <button className="ghost" onClick={() => toggle(u._id)}>{u.isActive ? 'Deactivate' : 'Activate'}</button></td></tr>
            ))}</tbody></table>
        </section>
      )}

      {tab === 'payroll' && (
        <section className="panel"><h2>Payroll</h2>
          <input type="month" value={month} onChange={(e) => setMonth(e.target.value)} />
          <table><thead><tr><th>Employee</th><th>Days</th><th>Raw h</th><th>Break h</th><th>Worked h</th><th>Earned</th><th>Paid leave</th><th>Unpaid leave</th><th>Net</th></tr></thead>
            <tbody>{payroll.map((p) => (
              <tr key={p.userId}><td>{p.name}</td><td>{p.daysWorked}</td><td>{p.rawHours}</td><td>{p.breakHours}</td><td>{p.workedHours}</td>
                <td>₹{p.earned}</td><td>₹{p.paidLeavePay}</td><td>−₹{p.leaveDeduction}</td><td><strong>₹{p.netSalary}</strong></td></tr>
            ))}</tbody></table>
        </section>
      )}

      {tab === 'leaves' && (
        <section className="panel"><h2>Leave requests</h2>
          <table><thead><tr><th>Employee</th><th>From</th><th>To</th><th>Type</th><th>Reason</th><th>Status</th><th></th></tr></thead>
            <tbody>{leaves.map((l) => (
              <tr key={l._id}><td>{l.user?.name}</td><td>{l.fromDate}</td><td>{l.toDate}</td><td>{l.type}</td><td>{l.reason}</td>
                <td><span className={'tag ' + l.status}>{l.status}</span></td>
                <td>{l.status === 'Pending' && <>
                  <button onClick={() => decide(l._id, 'Approved')}>Approve</button>
                  <button className="ghost" onClick={() => decide(l._id, 'Rejected')}>Reject</button></>}</td></tr>
            ))}</tbody></table>
        </section>
      )}
    </>
  );
}
