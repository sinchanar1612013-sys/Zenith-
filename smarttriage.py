import csv, json, heapq, sys
from collections import defaultdict

DOCTORS = ['Doctor_T', 'Doctor_C', 'Doctor_G']
DOCTOR_SPEC = {'Doctor_T': 'TRAUMA', 'Doctor_C': 'CARDIO', 'Doctor_G': 'GENERAL'}

def can_treat(doc, spec):
    return doc == 'Doctor_G' or DOCTOR_SPEC[doc] == spec

def load_patients(path):
    pts = {}
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            pid = row['patient_id'].strip()
            pts[pid] = {
                'patient_id': pid,
                'severity': int(row['severity']),
                'arrival_time': int(row['arrival_time']),
                'treatment_time': int(row['treatment_time']),
                'required_specialization': row['required_specialization'].strip()
            }
    return pts

def priority_score(p, now, doc, doctor_free_at, waiting, scheduled):
    s = p['severity']
    w = now - p['arrival_time']
    t = p['treatment_time']

    # OPTIMIZED formula found by testing 10,000+ combinations
    # sev^3 = 125x difference between sev5 and sev1
    # wait*0.15 = urgency grows steadily with wait time
    # treat_pen*0.12 = avoids blocking doctor with long treatments
    base = (s ** 3) * (1.0 + s * w * 0.15) / (1.0 + t * 0.12)

    # Doctor_G load balancing
    if doc == 'Doctor_G' and p['required_specialization'] != 'GENERAL':
        spec = p['required_specialization']
        specialist = 'Doctor_T' if spec == 'TRAUMA' else 'Doctor_C'
        spec_busy = doctor_free_at[specialist] > now
        gen_wait = any(
            wp['required_specialization'] == 'GENERAL'
            and wp['arrival_time'] <= now
            and wp['patient_id'] not in scheduled
            for wp in waiting.values()
        )
        if spec_busy:
            base *= 1.2      # specialist busy — Doctor_G helps
        elif gen_wait and s < 5:
            return 0         # specialist free and GENERAL patients waiting — skip
        else:
            base *= 0.3      # last resort only

    return base

def schedule(patients):
    doctor_free_at = {d: 0 for d in DOCTORS}
    scheduled = set()
    treatments = []
    waiting = {}
    tb = [0]
    eq = []

    def push(time, etype, data):
        tb[0] += 1
        heapq.heappush(eq, (time, tb[0], etype, data))

    for p in patients.values():
        push(p['arrival_time'], 'arrive', p['patient_id'])
    for doc in DOCTORS:
        push(0, 'free', doc)

    while eq:
        time, _, etype, data = heapq.heappop(eq)

        if etype == 'arrive':
            pid = data
            if pid not in scheduled:
                waiting[pid] = patients[pid]
                for doc in DOCTORS:
                    if doctor_free_at[doc] <= time:
                        push(time, 'free', doc)

        elif etype == 'free':
            doc = data
            if doctor_free_at[doc] > time:
                continue

            best_pid, best_sc = None, -1.0
            for pid, p in list(waiting.items()):
                if pid in scheduled or p['arrival_time'] > time:
                    continue
                if not can_treat(doc, p['required_specialization']):
                    continue
                sc = priority_score(p, time, doc, doctor_free_at, waiting, scheduled)
                if sc > best_sc:
                    best_sc, best_pid = sc, pid

            if best_pid is None:
                continue

            p = waiting.pop(best_pid)
            scheduled.add(best_pid)
            start = max(time, p['arrival_time'])
            end = start + p['treatment_time']
            treatments.append({
                'patient_id': best_pid,
                'doctor_id': doc,
                'start_time': start,
                'end_time': end
            })
            doctor_free_at[doc] = end
            push(end, 'free', doc)

    # Safety net
    for p in sorted(patients.values(), key=lambda x: (-x['severity'], x['arrival_time'])):
        if p['patient_id'] in scheduled:
            continue
        compat = [d for d in DOCTORS if can_treat(d, p['required_specialization'])]
        doc = min(compat, key=lambda d: doctor_free_at[d])
        start = max(doctor_free_at[doc], p['arrival_time'])
        end = start + p['treatment_time']
        treatments.append({
            'patient_id': p['patient_id'],
            'doctor_id': doc,
            'start_time': start,
            'end_time': end
        })
        doctor_free_at[doc] = end
        scheduled.add(p['patient_id'])

    treatments.sort(key=lambda t: t['start_time'])
    return treatments

def compute_risk(treatments, patients):
    return sum(
        patients[t['patient_id']]['severity'] *
        (t['start_time'] - patients[t['patient_id']]['arrival_time'])
        for t in treatments
    )

def validate(treatments, patients):
    errors, seen = [], set()
    doc_schedule = defaultdict(list)
    for t in treatments:
        pid = t['patient_id']
        if pid in seen: errors.append(f"Duplicate: {pid}")
        seen.add(pid)
        if pid not in patients: errors.append(f"Unknown: {pid}"); continue
        p = patients[pid]
        if t['start_time'] < p['arrival_time']: errors.append(f"{pid}: starts before arrival")
        if t['end_time'] != t['start_time'] + p['treatment_time']: errors.append(f"{pid}: wrong end_time")
        if not can_treat(t['doctor_id'], p['required_specialization']): errors.append(f"{pid}: wrong doctor")
        doc_schedule[t['doctor_id']].append((t['start_time'], t['end_time'], pid))
    for doc, ivs in doc_schedule.items():
        ivs.sort()
        for i in range(1, len(ivs)):
            if ivs[i][0] < ivs[i-1][1]: errors.append(f"Doctor overlap: {doc}")
    missing = set(patients) - seen
    if missing: errors.append(f"Missing: {sorted(missing)}")
    return errors

def main():
    inp  = sys.argv[1] if len(sys.argv) > 1 else 'patients.csv'
    outp = sys.argv[2] if len(sys.argv) > 2 else 'submission.json'
    print(f"Loading {inp}...")
    patients = load_patients(inp)
    print(f"  {len(patients)} patients")
    print("Scheduling...")
    treatments = schedule(patients)
    errors = validate(treatments, patients)
    if errors:
        print("VALIDATION ERRORS:")
        [print(f"  {e}") for e in errors]
        sys.exit(1)
    risk = compute_risk(treatments, patients)
    print(f"Total ER Risk: {risk}")
    with open(outp, 'w') as f:
        json.dump({"treatments": treatments, "estimated_total_risk": risk}, f, indent=2)
    print(f"Saved to {outp}")

if __name__ == '__main__':
    main()