# -*- coding: utf-8 -*-
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from pathlib import Path
from matplotlib import cm
import cmaps
import datetime
import os
from os.path import isfile, join
from os      import listdir
from mycolormap import colorkw
import shapefile 

from plot_function import onefigurebase
from mypkgs.writer.csvwriter import writer_csv_from_strlists

outpath = Path('../out/')

wpname = 'WINDPRO_NCU'
wpname = 'WINDPRO_TORI'
savepath = outpath / wpname
savepath.mkdir(parents=True, exist_ok=True)

wscolor = colorkw["ws_small"]
filepath = '../'+wpname+'/20220606/asd/'
#filename = 'w2022-06-06-00-00_06.asd'

filelist = [f for f in listdir(filepath) if isfile(join(filepath, f))]
dellist = []
for f in filelist:
    if f.find('00_')==-1 and f.find('30_')==-1:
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
    
for i in range(len(newtime)):
    timenow = newtime[i]
    varnow = {key:newvar[key][i, :] for key in newvar}
    strlists = []
    header = ""
    for key in varnow:
        header += f"{key},"
        strlists.append([f"{x:.2f}" for x in varnow[key]])
    header = header[:-1] + "\n"
    
    writer_csv_from_strlists(savepath / timenow.strftime("%Y%m%d%H%M%S%z"), strlists, header=header)
    

# filedt = []
# for t in newtime:
#     filedt.append(t.timestamp())
# tt,hh = np.meshgrid(np.array(filedt), newvar['HT'][0,:])
# print(newvar['HT'][0,:])
# #print(newvar['SPD'][9,:])
# #print(hh[:,0])
# #print(np.shape(tt))
# #print(np.shape(hh))
# ft = 30
# ax,fig = onefigurebase(figsize=[10,12],ft=ft,grid=False)
# ax.set_title(wpname+' ({:.3f}N, {:.3f}E)'.format(lat,lon),fontsize=ft)
# cmap = cmaps.wgne15
# bounds = np.arange(14)*1.25 + 10
# norm = mpl.colors.BoundaryNorm(bounds, cmap.N)
# # cmap = wscolor["cmap"]
# # norm = wscolor["norm"]


# def find_wind_with_h(hh, specific_h, u, v):
#     hh_temp = hh.copy()
#     hh_temp[hh - specific_h > 0] = -9999
#     ind = np.argmax(hh_temp, axis=1)
#     h_bot = hh[np.arange(hh.shape[0], dtype=int), ind]
#     h_top = hh[np.arange(hh.shape[0], dtype=int), ind+1]
#     templist = []
#     for var in [u, v]:
#         var_bot = var[np.arange(var.shape[0], dtype=int), ind]
#         var_top = var[np.arange(var.shape[0], dtype=int), ind+1]
#         newvar = (var_top*(specific_h-h_bot) + var_bot*(h_top-specific_h)) / (h_top - h_bot)
#         templist.append(newvar)
#     return templist[0], templist[1]

# specific_height = 0.5e3
# u, v = find_wind_with_h(newvar['HT'], specific_height, newvar['U'], newvar['V'])
# print(filedt[5:9])
# print(u[5:9])
# print(v[5:9])
# specific_height = 2.5e3
# u, v = find_wind_with_h(newvar['HT'], specific_height, newvar['U'], newvar['V'])
# # print(filedt[5:9])
# print(u[5:9])
# print(v[5:9])
# # exit()

# n = 3
# xx = tt[::n, :]
# yy = hh[::n, :]
# U = newvar['U'][:, ::n].transpose()/0.514
# V = newvar['V'][:, ::n].transpose()/0.514
# c = newvar['SPD'][:, ::n].transpose()
# ba = ax.barbs(xx,yy,U,V,c,cmap=cmap,norm=norm)
# cb = fig.colorbar(ba, orientation = 'horizontal')
# cb.ax.set_title('m/s', fontdict={'size':ft})
# cb.ax.tick_params(labelsize=ft-2)
# ax.set_ylim(0,6000)
# ax.set_ylabel("height (m)", fontsize=ft)

# plot_start = 4
# plot_end = 10
# #ax.set_xlim(filedt[plot_start-1]+600, filedt[plot_end-1]+600)
# xstart = filedt[0]+3600*4
# xend = filedt[0]+3600*9
# ax.set_xlim(xstart-1500, xend+300)

# #xticks = np.arange((plot_end - plot_start))*3600*1+filedt[plot_start]
# xticks = np.arange(xstart, xend+600, 3600)
# ax.set_xticks(xticks)
# tz  = datetime.timezone(datetime.timedelta(hours=0), name='UTC')
# xticklabels = []
# for xt in xticks:
#     if not xticklabels:
#         xticklabels.append(datetime.datetime.fromtimestamp(xt).astimezone(tz).strftime('%HZ\n%m/%d'))
#     else:
#         xticklabels.append(datetime.datetime.fromtimestamp(xt).astimezone(tz).strftime('%H'))
# ax.set_xticklabels(xticklabels)
# fig.set_tight_layout(True)
# plt.savefig(wpname+'z_t0606_zoomin')
# #print(newvar['HT'])