from scipy import stats, optimize
import numpy as np
from math import log
from statistics import NormalDist


#CALCULTING HANDOVER SHARE OVER 60 MINS USING THE LOGNORMAL MODEL
# row['Total number of handovers'], row['Handover within 15 mins'], row['Handover lost hours'], 60
def handover_over_60(n_total, n_within_15, lost_hours, limit):
    """Return (% over 60 lognormal, % over 60 exponential, sigma, mu)."""
    p15 = n_within_15 / n_total                      # share handed over within 15 min
    over15 = n_total - n_within_15                   # handovers over 15 min
    m = lost_hours * 60 / over15                     # mean minutes beyond 15, for those over 15
    target = m * (1 - p15)                           # mean minutes beyond 15, across ALL handovers

    # Lognormal: ln T ~ Normal(mu, sigma)
    z = stats.norm.ppf(p15)                          # z-score with p15 below it
    def excess(sigma):                               # E[(T - 15)+] for this sigma, mu tied to p15
        mu = np.log(15) - sigma * z
        d = (mu + sigma**2 - np.log(15)) / sigma
        return np.exp(mu + sigma**2 / 2) * stats.norm.cdf(d) - 15 * stats.norm.cdf(d - sigma)
    
    sigma = optimize.brentq(lambda s: excess(s) - target, 0.05, 6.0)   # solve for sigma
    mu = np.log(15) - sigma * z
    lognormal = stats.lognorm(s=sigma, scale=np.exp(mu)).sf(limit)       # sf = share ABOVE 60

    # Exponential tail beyond 15 minutes, with mean m
    exponential = (1 - p15) * np.exp(-(limit-15) / m)
    return 100 * lognormal, 100 * exponential, sigma, mu

#CALCULATING TIME WAIT IN EDs OVER 5 HOURS USING THE PIECEWISE RULE
def ed_wait_over5hrs(share_4h,share_8h,median_t):
    N = NormalDist()                      # standard normal: mean 0, sd 1
    # print(share_4h/100, median_t)
    med_t_arr = median_t.split(':')
    if int(med_t_arr[0])>=4:
        median_t = (int(med_t_arr[0]) * 60) + int(med_t_arr[1])
        t_4h = 240
        share_4 = share_4h/100
        # p4  = 0.341747                        # share within 4 h (240 min)
        # med = 403                             # median, minutes (share 0.5)
        t_5h = 300                             # time we want: 5 h
        
        frac = (log(t_5h) - log(t_4h)) / (log(median_t) - log(t_4h))
        z = N.inv_cdf(share_4) + frac * (N.inv_cdf(0.5) - N.inv_cdf(share_4))
        within = N.cdf(z)
        
        # print(f"within 5 h: {within:.4f}  over 5 h: {1 - within:.4f}")
        return f'{((1-within)*100):.4f}',f'{(within*100):.4f}'
    else:
        median_t = (int(med_t_arr[0]) * 60) + int(med_t_arr[1])
        t_4h = 240
        share_8 = share_8h/100
        share_4 = share_4h/100
        t_5h = 300  
        t_8h = 480

        frac = (log(t_5h) - log(t_4h)) / (log(t_8h) - log(t_4h))
        z = N.inv_cdf(share_4) + frac * (N.inv_cdf(share_8) - N.inv_cdf(share_4))
        within = N.cdf(z)
        return f'{((1-within)*100):.4f}',f'{(within*100):.4f}'


#CALCULATING VALUES FOR THE ORANGE CALLS THAT GOT CONVEYED TO THE ED
# def conveyed_Calls(all999, purple, red, orange):
#     all999 = int(all999)
#     purple = int(purple)
#     red = int(red)
#     orange = int(orange)

#     conveyed_Orange = all999 - (purple + red + orange)
#     return conveyed_Orange
    

#CALCULATING NUMBER OF PATIENTS WHO DIED IN THE MAJOR EDs:> Hold for now!!!!
def dead_patient(totl_att_m2, totl_adm_pro):
    # row['Data values_sort_x'],totl_adm_pro['Total died (BCUHB)'],totl_adm_pro['BCUHB total attendance']
    for idx,row in totl_adm_pro.iterrows():
        # print(row['Date_parsed'], totl_att_m2['Date_parsed'])
        if row['Date_parsed'] == totl_att_m2['Date_parsed']:
            dead = (totl_att_m2['Data values_sort_x'] * row['Total died (BCUHB)']) / row['BCUHB total attendance']
            break;

    return round(dead)


Z90 = NormalDist().inv_cdf(0.90)   # 1.2816

def minutes(hms):
    """'00:07:26' -> 7.433. Zero or '00:00:00' means no data (handling rule 1)."""
    h, m, s = (int(x) for x in str(hms).split(":"))
    total = h * 60 + m + s / 60
    return None if total == 0 else total

def share_over(time, description,series,index):
    """Percentage of responses longer than t minutes (lognormal rule, R5)."""
    
    time = minutes(time)
    if description.startswith('Median'):
        t = 8
        median = time
        p90 = minutes(series[index+1]) # print('median:>',median)
    else:
        t = 20
        median = minutes(series[index-1])
        p90 = time # print('90th:>', p90)
    # print('median outside:>',median)
    if median is None or p90 is None:
        return None
    mu = log(median); #print('mu:', mu)                 # centre of the log times
    sigma = (log(p90) - mu) / Z90; # print('sigma:', sigma)    # spread of the log times
    z = (log(t) - mu) / sigma; #print('z:', z)       # spreads above the median
    # print('Q:',NormalDist().cdf(z))
    return 100 * (1 - NormalDist().cdf(z))
