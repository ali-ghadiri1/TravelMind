"""Transparent editorial ranking, not a forecast or confirmed trip quote."""
from .budget import estimate

INTERESTS = ['nature','quiet','cool_weather','history','architecture','garden','poetry','mountain','coast','forest','food','museum','desert','religious','shopping']

def recommend(db, interests, guests, days, budget, month, origin=""):
    if (not isinstance(interests,list) or any(x not in INTERESTS for x in interests)
        or any(type(x) is not int for x in (guests,days,budget,month))
        or not 1<=guests<=20 or not 1<=days<=30 or budget<0 or not 0<=month<=12):
        raise ValueError('Invalid destination preferences')
    results=[]
    for slug,tags,months,nature,quiet,base in db.execute('SELECT * FROM destination_profiles'):
        matched=[]
        score=0
        for interest in set(interests):
            points = (nature if interest=='nature' else quiet if interest=='quiet' else
                      (3 if month and str(month) in months.split(',') else 0) if interest=='cool_weather' else
                      3 if interest in tags.split(',') else 0)
            if points: matched.append(interest); score+=points
        # Illustrative planning assumption: two guests per room, days-1 nights.
        lodging=base*((guests+1)//2)*max(0,days-1)
        if budget and lodging>budget: continue
        cost = estimate(db, slug, origin, guests, days, lodging, budget)
        results.append(dict(city=slug.title(),score=score,matched=sorted(matched), trip_cost=cost,
            lodging_estimate_toman=lodging,source_type='simulated_estimate',
            cool_months_editorial=[int(x) for x in months.split(',')],
            budget_remaining_before_other_costs_toman=budget-lodging if budget else None))
    return {'destinations':sorted(results,key=lambda x:(x['trip_cost']['budget_status']=='over_estimate',-x['score'],x['lodging_estimate_toman'],x['city']))[:5],
            'limitations':'Editorial preferences, not measured crowding or weather. Synthetic cost assumptions, not quotes. Intercity allowance unknown without a supported origin; distance allowance is not a route or fare. Transport mode and exact dates not priced. No confirmed availability. Month 0 means unknown.'}
