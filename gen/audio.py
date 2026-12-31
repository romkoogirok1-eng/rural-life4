# Синтез звуків (власні, без сторонніх ліцензій)
import numpy as np, os, wave
from scipy.signal import butter, lfilter
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "audio"); os.makedirs(OUT, exist_ok=True)
R = 22050
rg = np.random.default_rng(4)

def save(name, x, peak=0.8):
    x = x / (np.abs(x).max() + 1e-9) * peak
    with wave.open(f"{OUT}/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes((x*32767).astype("<i2").tobytes())

def filt(x, lo=None, hi=None, order=2):
    if lo and hi: b, a = butter(order, [lo/(R/2), hi/(R/2)], "band")
    elif hi: b, a = butter(order, hi/(R/2), "low")
    else: b, a = butter(order, lo/(R/2), "high")
    return lfilter(b, a, x)

def loopify(x, fade=0.15):
    n = int(fade*R)
    t = np.linspace(0, 1, n)
    y = x[:-n].copy()
    y[:n] = y[:n]*np.sqrt(t) + x[-n:]*np.sqrt(1 - t)
    return y

def engine_cycle(rpm_curve, load=0.5):
    """4-циліндровий дизель: імпульси згоряння + резонанси вихлопу; rpm_curve у кожній вибірці"""
    n = len(rpm_curve)
    phase = np.cumsum(rpm_curve/60*2/R)          # спалахів на секунду = rpm/30
    fire = np.floor(phase).astype(int)
    frac = phase - fire
    amp = 1 + .22*np.sin(fire*np.pi/2) + .08*rg.standard_normal(fire.max() + 2)[fire]
    pulse = np.exp(-frac*9)*amp
    knock = filt(rg.standard_normal(n), 900, 3200)*np.exp(-frac*14)*amp
    body = filt(pulse - pulse.mean(), 30, 420)*2.2 + filt(pulse, 90, 190)*2.0
    sub = .35*np.sin(2*np.pi*phase/2) + .25*np.sin(2*np.pi*phase)
    hiss = filt(rg.standard_normal(n), 200, 1800)*(.4 + pulse)*.12
    x = body + sub*.6 + knock*(.35 + load*.3) + hiss
    return np.tanh(x*1.4)

def engine_loop(name, rpm, load):
    period = 60/rpm*2                  # повний цикл = 2 оберти
    cycles = int(round(1.6/period))
    n = int(round(cycles*period*R))
    x = engine_cycle(np.full(n*2, n and cycles*2*60*R/n, float), load)[n:]   # без перехідного процесу
    save(name, x, .7)

engine_loop("engine_idle", 800, .3)
engine_loop("engine_mid", 1400, .55)
engine_loop("engine_high", 2100, .8)

# запуск: стартер, потім схоплювання
t = np.arange(int(R*1.6))/R
crank_env = (t < .95)*(.55 + .45*np.abs(np.sin(2*np.pi*4.6*t)))
whine = (np.sign(np.sin(2*np.pi*np.cumsum(180 + 60*np.sin(2*np.pi*4.6*t))/R))*.3 + filt(rg.standard_normal(len(t)), 300, 1500))*crank_env*.5
rpm = np.interp(t, [0, .7, .95, 1.15, 1.6], [220, 260, 700, 1150, 800])
run = engine_cycle(rpm, .5)*np.interp(t, [0, .65, .95, 1.6], [.15, .3, 1, .9])
x = whine + run
x[-int(R*.1):] *= np.linspace(1, 0, int(R*.1))
save("engine_start", x, .8)
t = np.arange(int(R*1.1))/R
x = engine_cycle(np.interp(t, [0, 1.1], [800, 160]), .2)*np.interp(t, [0, .5, 1.1], [1, .7, 0])
x += filt(rg.standard_normal(len(t)), 60, 300)*np.exp(-((t - .85)/.05)**2)*2
save("engine_stop", x, .7)

n = int(R*3)
def noise(): return rg.standard_normal(n)
g = filt(noise(), 500, 4000)*.5 + filt(noise(), None, 160)*2.5
clicks = np.zeros(n)
for i in rg.integers(0, n - 60, 700): clicks[i:i+60] += rg.standard_normal(60)*np.exp(-np.arange(60)/12)*rg.uniform(1, 4)
save("tire_gravel", loopify(g + filt(clicks, 700, 6000)), .5)
save("tire_asphalt", loopify(filt(noise(), 180, 900) + filt(noise(), None, 120)*2), .4)
save("tire_grass", loopify(filt(noise(), 900, 3500)*(.6 + filt(noise(), None, 12)*14) + filt(noise(), None, 130)*1.5), .4)

n = int(R*8); t = np.arange(n)/R
gust = .55 + .3*np.sin(2*np.pi*t/8*1) + .15*np.sin(2*np.pi*t/8*3 + 1)
save("wind", loopify((filt(noise(), 120, 700) + filt(noise(), 700, 2200)*.25*gust)*gust, .6), .35)
birds = np.zeros(n)
for k in range(17):
    start = rg.uniform(.2, 7.2); base = rg.uniform(2400, 4800); kind = k % 3
    for j in range(int(rg.integers(2, 6))):
        d = rg.uniform(.05, .14); i = int((start + j*rg.uniform(.1, .2))*R); m = int(d*R)
        if i + m >= n: break
        tt = np.arange(m)/R
        f = base*(1 + (.25*np.sin(tt/d*np.pi) if kind == 0 else -.3*tt/d if kind == 1 else .12*np.sin(2*np.pi*38*tt)))
        birds[i:i+m] += np.sin(2*np.pi*np.cumsum(f)/R)*np.sin(np.pi*tt/d)**2*rg.uniform(.25, 1)
birds += np.r_[np.zeros(int(.11*R)), birds[:-int(.11*R)]]*.25
save("birds", birds, .35)
cr = np.zeros(n)
for f, rate, ph in ((4300, 2.0, 0), (4750, 1.5, .3), (3950, 2.5, .6)):
    env = (np.sin(2*np.pi*(t*rate + ph)) > .2)*(np.sin(2*np.pi*t*28) > 0)
    cr += np.sin(2*np.pi*f*t)*filt(env.astype(float), None, 220)
save("crickets", cr, .2)
water = filt(noise(), 250, 1600)*(.7 + filt(noise(), None, 9)*10) + filt(noise(), 1800, 5000)*np.abs(filt(noise(), None, 20))*8
save("river", loopify(water, .5), .45)

m = int(R*1.5); ph = np.arange(m)/R
car = sum(np.sin(2*np.pi*f*ph)*a for f, a in ((62, 1), (124, .6), (186, .25), (248, .2))) + filt(rg.standard_normal(m), 200, 1200)*.9
save("car_loop", loopify(car), .5)

def tone(seq, dur=.09):
    out = []
    for f in seq:
        tt = np.arange(int(R*dur))/R
        out.append((np.sin(2*np.pi*f*tt) + .3*np.sin(4*np.pi*f*tt))*np.exp(-tt*22)*np.minimum(1, tt*400))
    return np.concatenate(out)
save("ui_click", tone([900], .06), .3)
save("ui_buy", tone([660, 880, 1320], .12), .5)
save("ui_error", tone([220, 180], .14), .5)
x = filt(rg.standard_normal(int(R*.25)), 80, 900)*np.exp(-np.arange(int(R*.25))/R*18)
save("hitch", x + tone([140], .25)*.8, .6)
print("звуки:", len([f for f in os.listdir(OUT) if f.endswith(".wav")]))
