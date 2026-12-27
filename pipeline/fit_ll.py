"""Second-order fit from latitude and longitude to the local metre frame, for the browser. Prints the six numbers for src/main.js and the worst error in the mapped area."""
import numpy as np
from config import *
C = (35.2, 31.78) if JLM else (34.774150, 32.078060); lo, la = np.meshgrid(np.linspace(35.13, 35.27, 41), np.linspace(31.715, 31.85, 41)) if JLM else np.meshgrid(np.linspace(34.70, 34.90, 41), np.linspace(31.98, 32.20, 41)); x, y = to_m.transform(lo.ravel(), la.ravel()); x, y = np.array(x) - OX, np.array(y) - OY; e, n = lo.ravel() - C[0], la.ravel() - C[1]
A = np.column_stack([e, e * n, n, np.ones_like(e)]); a = np.linalg.lstsq(A, x, rcond=None)[0]; B = np.column_stack([n, e, e * e, np.ones_like(e)]); b = np.linalg.lstsq(B, y, rcond=None)[0]; print([round(float(v), 3) for v in (*a[:3], *b[:3], a[3], b[3])], "worst error m", round(float(max(abs(A @ a - x).max(), abs(B @ b - y).max())), 2))
