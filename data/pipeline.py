print('My data pipeline\n---------------------------')
import pandas as pd
from pathlib import Path
from utilsFunctions import handover_over_60, ed_wait_over5hrs, share_over, dead_patient, minutes

#Data Extraction function
def pipeOutputs(file, dataframe):
    output_path = Path(f'pipe_outputs/{file}.csv')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return dataframe.to_csv(output_path, index=False)

rows = []      # every figure ends up here, one dictionary per row

def add(stage, measure, unit, entity, month, value, status, source_file, filter_used):
    rows.append({'stage': stage, 'measure': measure, 'unit': unit, 'entity': entity,
                 'month': month, 'value': value, 'status': status,
                 'source_file': source_file, 'filter': filter_used})

def month_code(label):          # 'January 2026' -> '2026-01'
    return pd.to_datetime(label, format='%B %Y').strftime('%Y-%m')

def hhmm(text):                 # '06:05' -> 365 minutes
    h, m = text.split(':')[:2]
    return int(h) * 60 + int(m)

# Source files
F_POP  = 'GP_Practices/deprivation-at-gp-cluster-level-v3-en-gb.csv'
F_FTE  = 'GP_Practices/number-of-gps-employed-in-general-practices-headcount-and-full-time-equivalent-by-gp-type-and-area-v5-en-gb.csv'
F_ASI  = 'WAST/Dangosyddion Gwasanaethau Ambiwlans 2025 Cyhoeddus Ambulance Services Indicators 2025 Public.xlsx'
F_AMB  = 'WAST/ambulance-activity-and-performance-measures-july-2025-onwards-v11-en-gbFULL.csv'
F_ED   = 'A&E_facilities/emergency-departments-performance-against-waiting-times-targets-october-2009-onwards-v4-en-gb.csv'
F_TIME = 'A&E_facilities/mean-and-median-time-spent-in-emergency-departments-by-area-hours-and-minutes-april-2012-onwards-v11-en-gb.csv'
F_OUT  = 'Admissions/outcome-of-attendances-in-major-emergency-departments-april-2012-onwards-v14-en-gb.csv'
F_BEDS = 'Beds/nhs-beds-bcuhb-by-site-specialty-group-and-month-april-2025-to-september-2026.csv'
F_DIS  = 'Social_care_councils/delayed-hospital-discharges-total-pathway-of-care-delays-and-total-days-delayed-april-2023-onwards-v11-en-gb.csv'

#0
#0 GENERAL PRACTICE

gp=pd.read_csv('raw/GP_Practices/deprivation-at-gp-cluster-level-v3-en-gb.csv')

gpDate = gp[gp['Date'] == '08/04/2026']
# CLUSTER POPULATION
clusterPop = gpDate[gpDate['Data description'].isin(['Cluster population'])]
# print(clusterPop)

#FULLY QUALIFIED GP FTE, 14 CLUSTERS
gp = pd.read_csv('raw/GP_Practices/number-of-gps-employed-in-general-practices-headcount-and-full-time-equivalent-by-gp-type-and-area-v5-en-gb.csv')
gpDate = gp[gp['Date'] == '31/12/2025']
gpFTE = gpDate[gpDate['Data description'] == 'Full-time equivalent (FTE)']
fqGPs = gpFTE[gpFTE['GPType'] == 'Fully qualified GPs']
fqGPs = fqGPs.rename(columns = {'Area_reference':'Cluster_reference'})
# print(fqGPs.columns)
clusterPopSingle = clusterPop.drop_duplicates(subset=['Cluster_reference'])
clusterPopSingle.columns
gpMerge = pd.merge(clusterPopSingle, fqGPs, on='Cluster_reference', how='inner', indicator=True)
gpMerge['Patients per GP FTE'] = gpMerge['Data values_sort_x']/gpMerge['Data values_sort_y']

gpMerge.columns
mergeSelectedCol = gpMerge[['Cluster_reference','Cluster', 'Data description_x', 'Data values_sort_x', 'Data description_y', 'Data values_sort_y', 'Patients per GP FTE']]
pipeOutputs('general_practice',mergeSelectedCol)
print('\nGP CLEANED DATA:> \n',mergeSelectedCol)
#
for _, r in mergeSelectedCol.iterrows():
    add('0 GP', 'Cluster population', 'patients', r['Cluster'], '2026-04-08',
        r['Data values_sort_x'], 'measured', F_POP, 'Date 08/04/2026; Cluster population')
    add('0 GP', 'Fully qualified GPs FTE', 'FTE', r['Cluster'], '2025-12-31',
        r['Data values_sort_y'], 'measured', F_FTE, 'Date 31/12/2025; FTE; Fully qualified GPs')
    add('0 GP', 'Patients per fully qualified GP FTE', 'patients/FTE', r['Cluster'], '2026',
        r['Patients per GP FTE'], 'derived', f'{F_POP}; {F_FTE}', 'population / FTE, joined on cluster code')

# the gap the piece must show: no value, status absent
add('0 GP', 'Waiting time for a GP appointment', 'minutes', 'all clusters', '2026-01..06',
    '', 'absent', 'none', 'not published in NHS Wales')

#1
#1 ROUTE
# PERIOD JAN 2026 - JUNE 2026
#ROUTE:> A SHARE OF MAJOR ED ATTENDANCE ARRIVING BY AMBULANCE.

asi19ii=pd.read_excel('raw/WAST/Dangosyddion Gwasanaethau Ambiwlans 2025 Cyhoeddus Ambulance Services Indicators 2025 Public.xlsx', sheet_name='ASI Data')
asi19ii.columns
# asi19ii['ASI 19ii - Tier 1 Major A&E Units']
lhb = asi19ii[asi19ii['Area'] == 'Betsi Cadwaladr']
lhb = lhb.rename(columns = {'ASI 19ii - Tier 1 Major A&E Units':'999 conveyance'})
timePeriod = lhb[lhb['Year'].dt.year == 2026]
# lhb
asi19ii_Tier1 = timePeriod[['999 conveyance']]
asi19ii_Tier1['Date'] = ['January 2026','February 2026', 'March 2026', 'April 2026', 'May 2026', 'June 2026']
#ED
majorED = pd.read_csv('raw/A&E_facilities/emergency-departments-performance-against-waiting-times-targets-october-2009-onwards-v4-en-gb.csv')
majorED = majorED[majorED['Hospital']=='Betsi Cadwaladr']
majorED = majorED[majorED['Hospital Type']=='Major Emergency Departments']
majorED = majorED[majorED['Target']=='Total attendances']
majorED=majorED[majorED['Date'].str.contains('2026')][['Date', 'Hospital', 'Data description', 'Data values_sort', 'Hospital Type', 'Target']]
majorED = majorED.rename(columns = {'Hospital':'Area'})
# majorED
# asi19ii_Tier1

# MERGE MAJOR-ED AND ASI TIER 1 DATA
route_ED_ASI = pd.merge(majorED, asi19ii_Tier1, on='Date',how='inner')
route_ED_ASI['Ambulance share %'] = (route_ED_ASI['999 conveyance']/route_ED_ASI['Data values_sort']) * 100
route_ED_ASI['Self-presenting'] = route_ED_ASI['Data values_sort']-route_ED_ASI['999 conveyance']
route_ED_ASI['Self-presenting share %'] = 100 - route_ED_ASI['Ambulance share %']
pipeOutputs('hospital_routes',route_ED_ASI)
print('\nHOSPITAL ROUTE:> \n',route_ED_ASI)
#
for _, r in route_ED_ASI.iterrows():
    m = month_code(r['Date'])
    add('1 Route', 'Conveyed to Tier 1 major EDs', 'patients', 'BCUHB', m,
        r['999 conveyance'], 'measured', F_ASI, 'ASI 19ii Tier 1')
    add('1 Route', 'Share of major-ED attendances arriving by ambulance', '%', 'BCUHB', m,
        r['Ambulance share %'], 'derived', f'{F_ASI}; {F_ED}', 'ASI 19ii Tier 1 / major ED attendances x 100')
    add('1 Route', 'Share self-presenting', '%', 'BCUHB', m,
        r['Self-presenting share %'], 'derived', f'{F_ASI}; {F_ED}', '100 - ambulance share')

#2 AMBULANCE:>
#CALLS BY CATEGORY
data = pd.read_csv('raw/WAST/ambulance-activity-and-performance-measures-july-2025-onwards-v11-en-gbFULL.csv')
data['Date_parsed'] = pd.to_datetime(data['Date'],format='%B %Y')
no_of_calls = data[data['Data description']=='Number of calls']
no_of_calls['Date_parsed'] = pd.to_datetime(no_of_calls['Date'],format='%B %Y')
no_of_calls = no_of_calls[no_of_calls['Date_parsed'].dt.year == 2026] 
no_of_calls['Data values_sort'] = no_of_calls['Data values_sort'].astype('int64') #CONVERTING STRING TO INT
no_of_calls = no_of_calls[['Date_parsed','Date', 'Data description', 'Data values_sort', 'Call category', 'Local health board']]
# print(no_of_calls)

#Here we will add total number of calls for purple + red + Orange + yellow + green for each month.
no_tt_calls = no_of_calls.groupby('Date')[['Data values_sort']].sum()
no_tt_calls['Data description'] = 'Total number of calls'
no_tt_calls = no_tt_calls.reset_index()
no_tt_calls['Date_parsed'] = pd.to_datetime(no_tt_calls['Date'], format='%B %Y')
no_tt_calls = no_tt_calls.sort_values('Date_parsed', ascending=False)

#Extracting PURPLE Calls only
no_of_cpurple = no_of_calls[no_of_calls['Call category'].str.contains('Purple')][['Date', 'Data description', 'Data values_sort','Call category']]
no_of_cpurple.index = no_tt_calls.index
no_tt_calls['Purple calls_to_ED'] = no_of_cpurple['Data values_sort']

#Extracting RED call only
no_of_cred = no_of_calls[no_of_calls['Call category'].str.contains('Red')][['Date', 'Data description', 'Data values_sort', 'Call category']]
no_of_cred.index = no_tt_calls.index
no_tt_calls['Red calls_to_ED'] = no_of_cred['Data values_sort']

#Extracting Orange calls only
no_of_corange = no_of_calls[no_of_calls['Call category'].str.contains('Orange')][['Date', 'Data description', 'Data values_sort', 'Call category']]
no_of_corange.index = no_tt_calls.index
no_tt_calls['All Orange calls'] = no_of_corange['Data values_sort']

no_tt_calls.index = route_ED_ASI.index

conveyance999 = route_ED_ASI[['Date', '999 conveyance']]
no_tt_calls['999 conveyance_to_ED'] = conveyance999['999 conveyance']
no_tt_calls['Orange calls_to_ED'] = no_tt_calls['999 conveyance_to_ED'] - (no_tt_calls['Purple calls_to_ED'] + no_tt_calls['Red calls_to_ED'])
no_tt_calls = no_tt_calls[['Date_parsed', 'Date', 'Data description', 'Data values_sort','999 conveyance_to_ED', 'Purple calls_to_ED', 'Red calls_to_ED','Orange calls_to_ED', 'All Orange calls']]

no_tt_calls = no_tt_calls.sort_values('Date_parsed').reset_index(drop=True)
rosc = data[(data['Data description'].str.contains('Return')) & data['Date'].str.contains('2026')]
rosc = rosc.sort_values('Date_parsed')[['Data description','Data values_sort']]
rosc.index = no_tt_calls.index
rosc = rosc.rename(columns={
 'Data description':'Data description_x',
 'Data values_sort':'Data values_sort_x'
})
no_tt_calls = pd.concat([no_tt_calls,rosc],axis=1)
pipeOutputs('/ambulance/calls_to_conveyance', no_tt_calls)
print('\nCALLS TO CONVEYANCE:> \n',no_tt_calls)
#
for _, r in no_tt_calls.iterrows():
    m = month_code(r['Date'])
    add('2 Ambulance', 'Number of calls', 'calls', 'Purple: Arrest', m,
        r['Purple calls_to_ED'], 'measured', F_AMB, 'Number of calls; Purple: Arrest')
    add('2 Ambulance', 'Number of calls', 'calls', 'Red: Emergency', m,
        r['Red calls_to_ED'], 'measured', F_AMB, 'Number of calls; Red: Emergency')
    add('2 Ambulance', 'ROSC rate', '%', 'Purple: Arrest', m,
        r['Data values_sort_x'], 'measured', F_AMB, 'ROSC rate; Purple')
    add('2 Ambulance', 'Conveyed figures outside Purple and Red (treated as Orange)', 'patients', 'BCUHB', m,
        r['Orange calls_to_ED'], 'inferred', f'{F_ASI}; {F_AMB}', 'R4: Tier 1 conveyances - Purple calls - Red calls')
    
#MEDIAN AND 90TH PERCENTILE,PURPLE, RED,ORANGE
med_n_90th = data[data['Data description'].isin(['Median ambulance response','90th percentile ambulance response'])]
med_n_90th = med_n_90th[med_n_90th['Date'].str.contains('2026', na=False)]
med_n_90th['Date_parsed'] = pd.to_datetime(med_n_90th['Date'], format="%B %Y") #changing date format
med_n_90th = med_n_90th.sort_values(['Date_parsed', 'Call category_sort'])
med_n_90th = med_n_90th[['Date_parsed','Date', 'Data description', 'Data values_sort', 'Call category', 'Local health board','Call category_sort']]
med_n_90th = med_n_90th[med_n_90th['Call category'].isin(['Purple: Arrest','Red: Emergency','Orange: Now'])]
med_n_90th = med_n_90th.reset_index(drop=True)

selected_series = med_n_90th['Data values_sort']
share_over_8_n_20 = []
for index, row in med_n_90th.iterrows():
    share = share_over(row['Data values_sort'], row['Data description'], selected_series, index)
    share_over_8_n_20.append(round(share, 2) if share != None else None)

med_n_90th['Share over 8&20mins (%)'] = share_over_8_n_20
pipeOutputs('/ambulance/response_time_to_hospital',med_n_90th)
print('\nAMBULANCE RESPONSE TIME TO HOSPITAL:> \n',med_n_90th)
#
for _, r in med_n_90th.iterrows():
    m, category = month_code(r['Date']), r['Call category']
    is_median = r['Data description'].startswith('Median')
    add('2 Ambulance', 'Median response' if is_median else '90th percentile response', 'minutes', category, m,
        minutes(r['Data values_sort']), 'measured', F_AMB, f"{r['Data description']}; {category}")
    if not category.startswith('Orange'):       # Orange has no published standard, so no share (R6)
        add('2 Ambulance', '% over 8 min' if is_median else '% over 20 min', '%', category, m,
            r['Share over 8&20mins (%)'], 'inferred', F_AMB, 'R5: lognormal from median and 90th percentile')

#999 conveyance (from route) = purple + red;
#remainder of 999 conveyance = Orange;
#Total number of call - 999 conveyance - remainder of 999 conveyance = yellow + green + some orange


#3
#3 HANDOVER:>
asi_handover=pd.read_excel('raw/WAST/Dangosyddion Gwasanaethau Ambiwlans 2025 Cyhoeddus Ambulance Services Indicators 2025 Public.xlsx', sheet_name='ASI Data')
asi_handover = asi_handover[asi_handover['Area'] == 'Betsi Cadwaladr']
asi_handover = asi_handover[asi_handover['Year'].dt.year == 2026]
asi_handover = asi_handover.rename(columns = {'ASI 20ii - TIER 1 (Major A&E Units) - Notification to handover within 15 minutes ':'Handover within 15 mins','ASI 20ii - TIER 1 (Major A&E Units) - Total Number of Handovers':'Total number of handovers','ASI 21 - Tier 1 Major A&E Units':'Handover lost hours'})
asi_handover=asi_handover.copy() #DEFRAGMENTING with copy()
asi_handover['Handover beyond 15 mins'] = asi_handover['Total number of handovers'] - asi_handover['Handover within 15 mins']
asi_handover['Share within 15 mins %'] = (asi_handover['Handover within 15 mins']/ asi_handover['Total number of handovers'])*100
asi_handover = asi_handover[['Year','Area','Total number of handovers','Handover within 15 mins','Share within 15 mins %','Handover lost hours','Handover beyond 15 mins']]


share_over_60mins = []
share_over_60exp = []
share_over_45mins = []
share_over_45exp = []

for index , row in asi_handover.iterrows():
    # first call: no limit given, so it uses 60
    lognm, ex, s, mu = handover_over_60(row['Total number of handovers'], row['Handover within 15 mins'], row['Handover lost hours'], 60)
    share_over_60mins.append(lognm)
    share_over_60exp.append(ex)

    # # second call: same row, but over 45 minutes
    lognm, ex, s, mu = handover_over_60(row['Total number of handovers'], row['Handover within 15 mins'], row['Handover lost hours'], 45)
    share_over_45mins.append(lognm)
    share_over_45exp.append(ex)

new_df=pd.DataFrame({
    'Share_over_60min%':share_over_60mins,
    'Share_over_60min_exp%':share_over_60exp,
    'Share_over_45min%': share_over_45mins,
    'Share_over_45min_exp%': share_over_45exp
    }, index=asi_handover.index)


asi_handover = pd.concat([asi_handover,new_df], axis=1) 
asi_handover['Average mins beyond 15'] = (60*asi_handover['Handover lost hours']) / asi_handover['Handover beyond 15 mins']
pipeOutputs('handover',asi_handover) 
print('\nHANDOVER DATA:>\n',asi_handover)
#
for _, r in asi_handover.iterrows():
    m = r['Year'].strftime('%Y-%m')             # 'Year' is already a date here
    for measure, unit, column, status, how in [
        ('Handovers (Tier 1)',                    'handovers', 'Total number of handovers', 'measured', 'ASI 20ii Tier 1 total'),
        ('% within 15 min (Tier 1)',              '%',         'Share within 15 mins %',    'measured', 'ASI 20ii Tier 1'),
        ('Lost hours beyond 15 min (Tier 1)',     'hours',     'Handover lost hours',       'measured', 'ASI 21 Tier 1'),
        ('% over 60 min (lognormal rule)',        '%',         'Share_over_60min%',         'inferred', 'R7: lognormal'),
        ('% over 60 min (exponential-tail rule)', '%',         'Share_over_60min_exp%',     'inferred', 'R7: exponential tail'),
        ('% over 45 min (lognormal rule)',        '%',         'Share_over_45min%',         'inferred', 'R7: lognormal'),
        ('% over 45 min (exponential-tail rule)', '%',         'Share_over_45min_exp%',     'inferred', 'R7: exponential tail'),
    ]:
        add('3 Handover', measure, unit, 'BCUHB Tier 1', m, r[column], status, F_ASI, how)


#4 ED:> # HERE WE WILL MEASURE BY 4HRS = 95% AND THERE SHOULD BE NO  12 HOURS WAIT
data = pd.read_csv('raw/A&E_facilities/emergency-departments-performance-against-waiting-times-targets-october-2009-onwards-v4-en-gb.csv')
majorED = data[data['Hospital Type'] == 'Major Emergency Departments']
major_sites = majorED[majorED['Hospital'].isin(['Wrexham Maelor Hospital (Major)','Ysbyty Glan Clwyd (Major)','Ysbyty Gwynedd (Major)'])]
major_sites = major_sites[major_sites['Date'].str.contains('2026')]
attendance_target = major_sites[major_sites['Data description'].isin(['Total attendances','Percentage of patients who spend less than the target time in an emergency department'])]

total_att = attendance_target[['Date','Hospital','Data description','Data values_sort','Target']]
total_att_ = total_att[total_att['Data description']=='Total attendances']
# total_att_
nhs_target = total_att[total_att['Data description']=='Percentage of patients who spend less than the target time in an emergency department']
# nhs_target
nhs_4h = nhs_target[nhs_target['Target']=='4 hour target']
nhs_4h['Data description']='Percentage of patients'
# nhs_4h.index = total_att_.index
total_att_m1 = pd.merge(total_att_,nhs_4h,on=['Date','Hospital'], how='inner')
nhs_8h = nhs_target[nhs_target['Target']=='8 hour target']
total_att_m1 = pd.merge(total_att_m1,nhs_8h,on=['Date','Hospital'], how='inner')
nhs_12h = nhs_target[nhs_target['Target']=='12 hour target']
total_att_m1 = pd.merge(total_att_m1,nhs_12h,on=['Date','Hospital'], how='inner', suffixes=('','_t'))

#cleaning out Hospital name
total_att_m1['Hospital'] = total_att_m1['Hospital'].str[:-8]
total_att_m1['Date_parsed'] = pd.to_datetime(total_att_m1['Date'], format='%B %Y')
total_att_m1 = total_att_m1.sort_values(['Date_parsed','Hospital'])

ed_rawdata = pd.read_csv('raw/A&E_facilities/mean-and-median-time-spent-in-emergency-departments-by-area-hours-and-minutes-april-2012-onwards-v11-en-gb.csv')
ed_data = ed_rawdata[ed_rawdata['Data description_reference'].isin(['Median'])]
ed_data = ed_data[ed_data['Area'].isin(['Ysbyty Glan Clwyd', 'Wrexham Maelor Hospital', 'Ysbyty Gwynedd'])]
ed_data = ed_data[ed_data['Date'].str.contains('2026')]
ed_data = ed_data.rename(columns = {'Area':'Hospital'})
ed_data = ed_data[['Date','Hospital','Data description','Data values_sort']]

ed_data['Date_parsed'] = pd.to_datetime(ed_data['Date'],format='%B %Y')
ed_data = ed_data.sort_values(['Date_parsed','Hospital'])
# FILTERING FOR THE MEAN ED TIME
ed_data_m = ed_rawdata[ed_rawdata['Data description_reference'].isin(['Mean'])]
ed_data_m = ed_data_m[ed_data_m['Area'].isin(['Ysbyty Glan Clwyd', 'Wrexham Maelor Hospital', 'Ysbyty Gwynedd'])]
ed_data_m = ed_data_m[ed_data_m['Date'].str.contains('2026')]
ed_data_m = ed_data_m.rename(columns = {'Area':'Hospital_x','Data description':'Data description_x','Data values_sort':'Data values_sort_x'})
ed_data_m = ed_data_m[['Date','Hospital_x','Data description_x','Data values_sort_x']]
ed_data_m['Date_parsed'] = pd.to_datetime(ed_data_m['Date'],format='%B %Y')
ed_data_m = ed_data_m.sort_values(['Date_parsed','Hospital_x'])
ed_data_m.index = ed_data.index
ed_data = pd.concat([ed_data,ed_data_m[['Data description_x','Data values_sort_x']]],axis=1)

total_att_m2 = pd.merge(total_att_m1,ed_data,on=['Date','Hospital','Date_parsed'],how='inner', suffixes=('','_s'))
total_att_m2[['Share beyond 5hrs','Share within 5hrs']] = total_att_m2.apply(lambda row: ed_wait_over5hrs(row['Data values_sort_y'],row['Data values_sort'],row['Data values_sort_s']), axis=1, result_type='expand')
total_att_m2['Share beyond 12hrs'] = 100 - total_att_m2['Data values_sort_t']
#
for _, r in total_att_m2.iterrows():
    m, site = month_code(r['Date']), r['Hospital']
    add('4 ED', 'Attendances', 'patients', site, m, r['Data values_sort_x'], 'measured', F_ED, 'Total attendances')
    add('4 ED', '% within 4 h', '%', site, m, r['Data values_sort_y'], 'measured', F_ED, '4 hour target')
    add('4 ED', '% within 8 h', '%', site, m, r['Data values_sort'], 'measured', F_ED, '8 hour target')
    add('4 ED', '% within 12 h', '%', site, m, r['Data values_sort_t'], 'measured', F_ED, '12 hour target')
    add('4 ED', '% over 12 h (breach of 12 h standard)', '%', site, m,
        r['Share beyond 12hrs'], 'measured', F_ED, '100 - % within 12 h')
    add('4 ED', 'Median time in ED', 'minutes', site, m, hhmm(r['Data values_sort_s']), 'measured', F_TIME, 'Median')
    add('4 ED', 'Mean time in ED', 'minutes', site, m, hhmm(r['Data values_sort_x_s']), 'measured', F_TIME, 'Mean')
    add('4 ED', '% over 5 h (all attendances)', '%', site, m,
        float(r['Share beyond 5hrs']), 'inferred', f'{F_ED}; {F_TIME}', 'R8: piecewise rule')

#5
#5 ADMISSION:>
data = pd.read_csv('raw/Admissions/outcome-of-attendances-in-major-emergency-departments-april-2012-onwards-v14-en-gb.csv')
data_tp = data[data['Date'].str.contains('2026')]
data_tp['Date_parsed'] = pd.to_datetime(data_tp['Date'],format='%B %Y')
data_tp = data_tp[data_tp['Date_parsed'].dt.month < 7]
same_hosp = data_tp[data_tp['Data description'].isin(['Admitted to the same hospital'])]
diff_hosp = data_tp[data_tp['Data description'] == 'Admitted to a different hospital']
totl_att = data_tp[data_tp['Data description'] == 'Total Attendances']
totl_att = totl_att[['Date_parsed','Date','Data description','Data values_sort']]
# totl_att
same_hosp = same_hosp[['Date_parsed','Date','Data description','Data values_sort']]
# same_hosp
diff_hosp = diff_hosp[['Date_parsed','Date','Data description','Data values_sort']]
# diff_hosp
totl_adm = pd.merge(same_hosp, diff_hosp, on=['Date_parsed','Date'], how='inner')
totl_adm['Total admissions Wales'] = totl_adm['Data values_sort_x'] + totl_adm['Data values_sort_y']

#TOTAL ATTENDANCE WALES (eg.64,882 in January) / TOTAL ADIMISSION WALES = BCUHB SHARE OF ADMISSION in %
totl_att.index = totl_adm.index
totl_adm['Total attendances Wales'] = totl_att['Data values_sort']
totl_adm['Admission share %'] = ((totl_adm['Total admissions Wales']/ totl_att['Data values_sort']) *100)
# totl_adm

#To get the total attendance for BCUHB, we add up the three major sites FROM #4 ED
attendance_target = attendance_target[attendance_target['Data description'] == 'Total attendances']
attendance_target = attendance_target.groupby('Date')[['Data values_sort']].sum()

attendance_target = attendance_target.reset_index()
attendance_target['Date_parsed'] = pd.to_datetime(attendance_target['Date'],format='%B %Y')
attendance_target = attendance_target.sort_values('Date_parsed')

#TO GET BCUHB ADMISSION SHARE
totl_adm = totl_adm.sort_values('Date_parsed')
attendance_target.index = totl_adm.index
totl_adm['BCUHB total attendance'] = attendance_target['Data values_sort']
totl_adm['BCUHB admission share %'] = totl_adm['Admission share %'] * 27.0 / 22.3 #This raises the wales share to board level
totl_adm['BCUHB admissions'] = ((totl_adm['BCUHB admission share %']/100) * attendance_target['Data values_sort']).round()
# totl_adm
# attendance_target
# total_att_m2.head()
died_in_ED = data_tp[data_tp['Data description'] == 'Died in the department']
died_in_ED = died_in_ED[['Date_parsed','Date', 'Data description', 'Data values_sort']]
died_in_ED = died_in_ED.sort_values('Date_parsed')
died_in_ED.index = totl_adm.index
# died_in_ED
totl_adm_pro = pd.merge(totl_adm,died_in_ED, on=['Date_parsed','Date'], how='inner')
totl_adm_pro = totl_adm_pro.rename(columns = {'Data description':'Data description (Wales)'})
totl_adm_pro['Died in ED share % (BCUHB)'] = (totl_adm_pro['Data values_sort'] / totl_adm_pro['Total attendances Wales'])*100
totl_adm_pro['Total died (BCUHB)'] = ((totl_adm_pro['Died in ED share % (BCUHB)']/100) * totl_adm_pro['BCUHB total attendance']).round()
died = [dead_patient(row, totl_adm_pro) for index, row in total_att_m2.iterrows()]
total_att_m2['Died in the ED'] = died
pipeOutputs('ED_data',total_att_m2)
print('\nED DATA:>\n', total_att_m2)

pipeOutputs('admissions_data', totl_adm_pro)
print('\nADMISSIONS DATA:>\n',totl_adm_pro)
#
AUDIT = 'Audit Wales 4989A2025 (July 2025), para. 73'
for _, r in totl_adm_pro.iterrows():
    m = month_code(r['Date'])
    add('5 Admission', 'Wales major-ED attendances', 'patients', 'Wales', m,
        r['Total attendances Wales'], 'measured', F_OUT, 'Total Attendances')
    add('5 Admission', 'Wales major-ED admissions', 'patients', 'Wales', m,
        r['Total admissions Wales'], 'measured', F_OUT, 'Admitted to the same + a different hospital')
    add('5 Admission', 'Share of major-ED attendances admitted', '%', 'Wales', m,
        r['Admission share %'], 'derived', F_OUT, 'admissions / Total Attendances x 100')
    add('5 Admission', 'Share of major-ED attendances admitted', '%', 'BCUHB', m,
        r['BCUHB admission share %'], 'inferred', f'{F_OUT}; {AUDIT}', 'R9: Wales share x 27.0 / 22.3')
    add('5 Admission', 'Estimated admissions from major EDs', 'patients', 'BCUHB', m,
        r['BCUHB admissions'], 'inferred', f'{F_OUT}; {F_ED}; {AUDIT}', 'R9: raised share x BCUHB attendances')
    # deaths belong to stage 4, not stage 5
    add('4 ED', 'Deaths in major EDs', 'patients', 'Wales', m,
        r['Data values_sort'], 'measured', F_OUT, 'Died in the department')
    add('4 ED', 'Share of major-ED attendances ending in a death in the department', '%', 'Wales', m,
        r['Died in ED share % (BCUHB)'], 'derived', F_OUT, 'died / Total Attendances x 100')
    add('4 ED', 'Estimated deaths in the department', 'patients', 'BCUHB', m,
        r['Total died (BCUHB)'], 'inferred', f'{F_OUT}; {F_ED}', 'R11: Wales share x BCUHB attendances')

#6 BEDS:>
data = pd.read_csv('raw/Beds/nhs-beds-bcuhb-by-site-specialty-group-and-month-april-2025-to-september-2026.csv')
beds = data[data['Specialty group'].isin(['Medical Acute', 'Surgical Acute'])]
beds = beds[beds['Month'].between('2026-01', '2026-06')]
sites = ['Wrexham Maelor Hospital', 'Ysbyty Glan Clwyd', 'Ysbyty Gwynedd']
beds = beds[beds['Site'].isin(sites)]
beds = beds.groupby(['Site', 'Month'], as_index=False)[
    ['Average daily available beds', 'Average daily occupied beds']].sum()
beds['Share of occupied beds%'] = (beds['Average daily occupied beds']/beds['Average daily available beds']) * 100
# beds
pipeOutputs('Beds_Data',beds)
print('\nBEDS DATA:>\n',beds)
#
for _, r in beds.iterrows():
    for measure, unit, column, status in [
        ('Medical and surgical beds available (daily average)', 'beds', 'Average daily available beds', 'measured'),
        ('Medical and surgical beds occupied (daily average)',  'beds', 'Average daily occupied beds',  'measured'),
        ('Medical and surgical bed occupancy',                  '%',    'Share of occupied beds%',      'derived'),
    ]:
        add('5 Ward beds', measure, unit, r['Site'], r['Month'], round(r[column], 4), status,
            F_BEDS, 'Medical Acute + Surgical Acute')

#7 DISCHARGE:>
data = pd.read_csv('raw/Social_care_councils/delayed-hospital-discharges-total-pathway-of-care-delays-and-total-days-delayed-april-2023-onwards-v11-en-gb.csv',low_memory=False)
#Filtering
lhb_data = data[data['Local health board'] == 'Betsi Cadwaladr']
lhb_data = lhb_data[lhb_data['Local authority of residence'] == 'Wales']
lhb_data = lhb_data[lhb_data['Reason for delay'] == 'Total']
lhb_data['Date_parsed'] = pd.to_datetime(lhb_data['Date'], format='%B %Y')
lhb_data = lhb_data[lhb_data['Date'].str.contains('2026')]
lhb_data_patients = lhb_data[lhb_data['Data description']=='count of delays']
lhb_data_patients = lhb_data_patients[['Date_parsed','Date','Local health board','Data description','Data values_sort']]

lhb_data_days = lhb_data[lhb_data['Data description']=='count of days delayed']
lhb_data_days = lhb_data_days[['Date','Local health board','Data description','Data values_sort']]
# lhb_data_days
lhb_patients_days = pd.merge(lhb_data_patients, lhb_data_days, on=['Date','Local health board'], how='inner')
lhb_patients_days['Mean days delayed'] = lhb_patients_days['Data values_sort_y']/lhb_patients_days['Data values_sort_x']
# lhb_patients_days
actual_days_mn = {
    'January 2026':31,
    'February 2026':28,
    'March 2026':31,
    'April 2026':30,
    'May 2026':31,
    'June 2026':30
}
days_mn = pd.Series(actual_days_mn, name='Actual days (month)')
days_mn = days_mn.reset_index()
days_mn = days_mn.rename(columns = {'index':'Date'})

lhb_patients_days = lhb_patients_days.sort_values('Date_parsed')
# 
lhb_patients_days.index = days_mn.index
lhb_patients_days['Actual days in month'] = days_mn['Actual days (month)']
lhb_patients_days['Patients entering a delay'] = (lhb_patients_days['Data values_sort_x']*lhb_patients_days['Actual days in month'])/lhb_patients_days['Mean days delayed']

#Patients entering a delay / BCUHB admissions 
lhb_patients_days['Share of admitted patients delayed %'] = (lhb_patients_days['Patients entering a delay'] / totl_adm_pro['BCUHB admissions']) * 100
pipeOutputs('discharge_data',lhb_patients_days)
print('\nDISCHARGE DATA:>\n',lhb_patients_days)
#
for _, r in lhb_patients_days.iterrows():
    m = month_code(r['Date'])
    add('6 Discharge', 'Patients delayed over 48 h at census', 'patients', 'BCUHB', m,
        r['Data values_sort_x'], 'measured', F_DIS, 'count of delays; Reason = Total')
    add('6 Discharge', 'Days delayed at census', 'days', 'BCUHB', m,
        r['Data values_sort_y'], 'measured', F_DIS, 'count of days delayed; Reason = Total')
    add('6 Discharge', 'Mean days delayed so far, per delayed patient', 'days', 'BCUHB', m,
        r['Mean days delayed'], 'derived', F_DIS, 'days / patients')
    add('6 Discharge', "Patients entering a delay per month (Little's law)", 'patients/month', 'BCUHB', m,
        r['Patients entering a delay'], 'inferred', F_DIS, 'R12: patients / mean days x days in month')
    add('6 Discharge', 'Share of admitted patients whose discharge is delayed', '%', 'BCUHB', m,
        r['Share of admitted patients delayed %'], 'inferred', f'{F_DIS}; {F_OUT}; {F_ED}; {AUDIT}',
        'R12: patients entering a delay / estimated admissions')


pipeOutputs('figures_JanJun2026', pd.DataFrame(rows))