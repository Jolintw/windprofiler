# -*- coding: utf-8 -*-
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import cm
import cmaps
import datetime
import os
from os.path import isfile, join
from os      import listdir
import shapefile 

from plot_function import onefigurebase

picpath = '../pic/'

if not os.path.isdir(picpath):
    os.makedirs(picpath)

wpname = 'WINDPRO_NCU'
# wpname = 'WINDPRO_TORI'

filepath = '../'+wpname+'/20220606/asd/'
#filename = 'w2022-06-06-00-00_06.asd'

filelist = [f for f in listdir(filepath) if isfile(join(filepath, f))]
dellist = []
for f in filelist:
    if f.find('00_')==-1:
        dellist.append(f)
for filename in dellist:
    filelist.remove(filename)
filelist.sort()

tz  = datetime.timezone(datetime.timedelta(hours=0), name='UTC')
filetime = []
for filename in filelist:
    filetime.append(datetime.datetime.strptime(filename[1:17]+'+0000','%Y-%m-%d-%H-%M%z').astimezone(tz))
with open(filepath+filename) as f:
    lines = f.readlines()
    start = []
    end = []
    i = -1
    for line in lines:
        i = i+1
        if i==2:
            lat = float(line.split()[0])/100
            lon = float(line.split()[1])/100
            lat_minutepart = lat - np.ceil(lat)
            lon_minutepart = lon - np.ceil(lon)
            lat = np.ceil(lat) + lat_minutepart * 100 / 60
            lon = np.ceil(lon) + lon_minutepart * 100 / 60
        if line.find('HT')>-1:
            start.append(i+1)
        if line.find('$')>-1:
            end.append(i)
print(lat)
print(lon)
alltvar = {}
varlist = ['HT','SPD','DIR','U','V','W']
for k in varlist:
    alltvar[k] =  []
for filename in filelist:
    totalvar = {}
    for i in range(len(start)):
        var = {}
        var['HT'], var['SPD'], var['DIR'], var['U'], var['V'], var['W']=np.loadtxt(filepath+filename,skiprows=start[i],max_rows=end[i]-start[i],usecols=(0,1,2,4,5,6), unpack=True)
        if i==0:
            for k in varlist:
                totalvar[k] = np.copy(var[k])
        else:
            for k in varlist:
                totalvar[k] = np.append(totalvar[k], var[k])
    #zsort = np.argsort(totalvar['HT'])
    zsort = []
    zlast = 99999
    for iz in np.arange(totalvar['HT'].shape[0], dtype=int)[::-1]:
        if totalvar['HT'][iz] > zlast:
            continue
        else:
            zsort.append(iz)
            zlast = totalvar['HT'][iz]
    zsort = np.array(zsort)[::-1]
    for k in varlist:
        totalvar[k] = totalvar[k][zsort]
    for k in ['DIR','U','V','W']:
        totalvar[k][totalvar['SPD']>999] = np.nan
    totalvar['SPD'][totalvar['SPD']>999] = np.nan
    
    
    """
    temp = 0
    newindex = []
    for iz in range(np.shape(totalvar['HT'])[0]):
        if totalvar['HT'][iz]-temp<1:
            continue
        else:
            temp = totalvar['HT'][iz]
            newindex.append(iz)
    temp = -1
    newvar = {}
    for k in varlist:
        newvar[k] =  []
    for iz in newindex:
        if temp+1==iz:
            for k in varlist:
                newvar[k].append(totalvar[k][iz])
        else:
            for k in varlist:
                newvar[k][-1] = np.nanmean(totalvar[k][temp:iz])
                newvar[k].append(totalvar[k][iz])
        temp = iz
    """
    for k in varlist:
        #alltvar[k].append(newvar[k])
        alltvar[k].append(totalvar[k])

for k in varlist:
    alltvar[k] = np.array(alltvar[k])

temp = 0
newindex = []
newtime = []
for iz in range(len(filetime)):
    if filetime[iz]==temp:
        continue
    else:
        temp = filetime[iz]
        newtime.append(filetime[iz])
        newindex.append(iz)

temp = -1
newvar = {}
for k in varlist:
    newvar[k] =  []
for iz in newindex:
    if temp+1==iz:
        for k in varlist:
            newvar[k].append(alltvar[k][iz,:])
    else:
        for k in varlist:
            newvar[k][-1] = np.nanmean(alltvar[k][temp:iz,:],axis=0)
            newvar[k].append(alltvar[k][iz,:])
    temp = iz
for k in varlist:
    newvar[k] = np.array(newvar[k])
    


filedt = []
for t in newtime:
    filedt.append(t.timestamp())
tt,hh = np.meshgrid(np.array(filedt), newvar['HT'][0,:])
print(newvar['HT'][0,:])
#print(newvar['SPD'][9,:])
#print(hh[:,0])
#print(np.shape(tt))
#print(np.shape(hh))
NCL_wind_17lev = cmaps.wind_17lev
cmap = NCL_wind_17lev[1:]
bounds = np.arange(13) * 3
norm = mpl.colors.BoundaryNorm(bounds, cmap.N)
ft = 30
ax,fig = onefigurebase(figsize=[18,12],ft=ft,grid=False)
ax.set_title(wpname+' ({:.3f}N, {:.3f}E)'.format(lat,lon),fontsize=ft)
# cmap = cmaps.wgne15
# bounds = np.arange(8)*5
# norm = mpl.colors.BoundaryNorm(bounds, cmap.N)
ba = ax.barbs(tt,hh,newvar['U'].transpose()/0.514,newvar['V'].transpose()/0.514,newvar['SPD'].transpose(),cmap=cmap,norm=norm)
cb = fig.colorbar(ba, orientation = 'horizontal')
cb.ax.set_title('m/s', fontdict={'size':ft})
cb.ax.tick_params(labelsize=ft-2)
ax.set_ylim(0,6000)
#ax.set_xlim()

xticks = np.arange(4)*3600*6+filedt[0]
ax.set_xticks(xticks)
tz  = datetime.timezone(datetime.timedelta(hours=0), name='UTC')
xticklabels = []
for xt in xticks:
    if not xticklabels:
        xticklabels.append(datetime.datetime.fromtimestamp(xt).astimezone(tz).strftime('%HZ\n%m/%d'))
    else:
        xticklabels.append(datetime.datetime.fromtimestamp(xt).astimezone(tz).strftime('%HZ'))
ax.set_xticklabels(xticklabels)
plt.savefig(wpname+'z_t0606')

# 
ax,fig = onefigurebase(figsize=[10,12],ft=ft,grid=False)
# ax.set_title(wpname+' ({:.3f}N, {:.3f}E)'.format(lat,lon),fontsize=ft)
# cmap = cmaps.wgne15
# bounds = np.arange(8)*5
# norm = mpl.colors.BoundaryNorm(bounds, cmap.N)
ba = ax.barbs(tt,hh/1000,newvar['U'].transpose()/0.514,newvar['V'].transpose()/0.514,newvar['SPD'].transpose(),cmap=cmap,norm=norm)
cb = fig.colorbar(ba, orientation = 'horizontal')
cb.ax.set_title('m/s', fontdict={'size':ft})
cb.ax.tick_params(labelsize=ft-2)
ax.set_ylim(0,6)
ax.set_ylabel("height (km)", fontsize=ft)
#ax.set_xlim()

xticks = np.arange(5)*3600*2+filedt[0]
ax.set_xticks(xticks)
tz  = datetime.timezone(datetime.timedelta(hours=0), name='UTC')
xticklabels = []
for xt in xticks:
    if not xticklabels:
        xticklabels.append(datetime.datetime.fromtimestamp(xt).astimezone(tz).strftime('%H Z\n%m/%d'))
    else:
        xticklabels.append(datetime.datetime.fromtimestamp(xt).astimezone(tz).strftime('%H Z'))
ax.set_xticklabels(xticklabels)
ax.set_xlim([3600*(-0.5)+filedt[0], 3600*8.2+filedt[0]])


plt.savefig(wpname+'z_t0606_0008')