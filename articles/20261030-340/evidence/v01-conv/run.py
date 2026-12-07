import numpy as np, torch, torch.nn.functional as F, time
from sklearn.datasets import load_digits

rng = np.random.default_rng(0)

def conv2d_naive(x, w, b=None, pad=0, stride=1):
    # x: (C,H,W) float64, w: (O,C,KH,KW)
    C,H,W = x.shape; O,_,KH,KW = w.shape
    xp = np.pad(x, ((0,0),(pad,pad),(pad,pad)), mode="constant")
    OH = (H + 2*pad - KH)//stride + 1
    OW = (W + 2*pad - KW)//stride + 1
    out = np.zeros((O,OH,OW), dtype=x.dtype)
    for o in range(O):
        for i in range(OH):
            for j in range(OW):
                patch = xp[:, i*stride:i*stride+KH, j*stride:j*stride+KW]
                out[o,i,j] = np.sum(patch * w[o]) + (0 if b is None else b[o])
    return out

x = rng.normal(size=(3,9,9)).astype(np.float64)
w = rng.normal(size=(5,3,3,3)).astype(np.float64)
b = rng.normal(size=5).astype(np.float64)
y_np = conv2d_naive(x,w,b,pad=1,stride=2)
y_t = F.conv2d(torch.tensor(x).unsqueeze(0), torch.tensor(w), torch.tensor(b), padding=1, stride=2)
y_t = y_t.squeeze(0).numpy()
print("[conv] numpy shape", y_np.shape, "torch shape", y_t.shape)
print("[conv] max_abs_diff = %.3e" % np.max(np.abs(y_np - y_t)))

# Sobel edge detect on one digit
d = load_digits()
img = d.images[0].astype(np.float64)  # 8x8, values 0..16
kx = np.array([[-1,0,1],[-2,0,2],[-1,0,1]], float)
ky = np.array([[-1,-2,-1],[0,0,0],[1,2,1]], float)
gx = conv2d_naive(img[None], kx[None,None], pad=1)[0]
gy = conv2d_naive(img[None], ky[None,None], pad=1)[0]
mag = np.hypot(gx,gy)
print("[sobel] raw pixel mean=%.3f std=%.3f" % (img.mean(), img.std()))
print("[sobel] edge magnitude mean=%.3f max=%.3f" % (mag.mean(), mag.max()))
print("[sobel] center 4x4 edge magnitude:")
print(np.round(mag[2:6,2:6],1))
print("[sobel] border mean=%.3f interior mean=%.3f" % (mag[:2].mean(), mag[2:6,2:6].mean()))

# parameter sharing: fully-connected vs conv on 32x32x3
H=W=32; C=3; O=16
fc_params = H*W*C*O + O
conv_params = O*C*3*3 + O
print("[params] 32x32x3 -> %d units, FC = %d ; 3x3 conv with %d filters = %d ; ratio = %.1fx" % (O, fc_params, O, conv_params, fc_params/conv_params))

# timing: naive conv on a 32x32x3 with 16 filters
x2 = rng.normal(size=(C,H,W))
w2 = rng.normal(size=(O,C,3,3))
t0=time.perf_counter(); conv2d_naive(x2,w2,pad=1); t1=time.perf_counter()
tt = F.conv2d(torch.tensor(x2).unsqueeze(0), torch.tensor(w2), padding=1)
t2=time.perf_counter()
print("[time] naive python conv %.1f ms ; torch conv %.2f ms ; speedup %.0fx" % ((t1-t0)*1e3,(t2-t1)*1e3,(t1-t0)/(t2-t1)))
