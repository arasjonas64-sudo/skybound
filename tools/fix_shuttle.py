# after build_aircraft.py shuttle: wheels disappear behind the gear doors when the gear is up, and the bay doors are seen from both sides
import json, os
p = os.path.join(os.path.dirname(__file__), '../assets/aircraft/shuttle/model.json'); J = json.load(open(p))
for g in J['groups']:
    if 'LandingGears' in g['src']: g['sel'] = [['greater-than', ['p', 'fdm/jsbsim/gear/gear-pos-norm'], 0.25]]
    if 'payload' in ' '.join(g['n']): g['two'] = True
json.dump(J, open(p, 'w'), separators=(',', ':'))
