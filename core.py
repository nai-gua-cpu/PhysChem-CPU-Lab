import math
import numpy as np

keys = ['temperature_C', 'gauge_kPa', 'air_kPa']

def analyze(rows):
    if not isinstance(rows,list) or not 3 <= len(rows) <= 500:
        raise ValueError('请输入 3 至 500 组观测值')
    out = []
    for i,row in enumerate(rows,1):
        if not isinstance(row,dict) or any(type(row.get(k)) not in (float,int) or abs(row[k])>1e7 or not math.isfinite(row[k]) for k in keys):
            raise ValueError(f'第 {i} 行需要三个有效数字，请检查空格和单位')
        t,g,a = [row[k] for k in keys]
        T,P = t+273.15,a+g
        if T<=0 or P<=0 or a<=0:
            raise ValueError(f'第 {i} 行的绝对温度、大气压和绝对压力必须为正')
        out.append(dict(zip(keys,[t,g,a]),T_K=T,P_kPa=P,invT=1/T,lnP=math.log(P)))
    T,P,x,y = np.array([[r[k] for r in out] for k in ['T_K','P_kPa','invT','lnP']])
    if len(set(T))<3 or np.ptp(y)==0 or np.ptp(x)<1e-14:
        raise ValueError('需要至少三个不同温度和有变化的绝对压力')
    dx=x-x.mean()
    slope=float(dx@(y-y.mean())/(dx@dx))
    b=float(y.mean()-slope*x.mean())
    res=y-(slope*x+b)
    se=float(np.linalg.norm(res)/math.sqrt((len(x)-2)*(dx@dx)))
    poly,stats=np.polynomial.Polynomial.fit(T,P,2,full=True)
    if stats[1]<3:
        raise ValueError('温度分布不足以拟合二次曲线')
    return dict(rows=out,slope_K=slope,intercept=b,r2=float(1-res@res/np.sum((y-y.mean())**2)),
                enthalpy_kJ_mol=-slope*0.008314,se_kJ_mol=se*0.008314,
                quadratic=poly.convert().coef.tolist(),warning='斜率非负，请检查压力符号和温度单位。' if slope>=0 else '')
