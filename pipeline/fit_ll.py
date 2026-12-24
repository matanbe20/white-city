"""Second-order fit from latitude and longitude to the local metre frame, for the browser. Prints the six numbers for src/main.js and the worst error in the mapped area."""
import numpy as np
from config import *
lo, la = np.meshgrid(np.linspace(34.70, 34.90, 41), np.linspace(31.98, 32.20, 41)); x, y = to_m.transform(lo.ravel(), la.ravel()); x, y = np.array(x) - OX, np.array(y) - OY; e, n = lo.ravel() - 34.774150, la.ravel() - 32.078060
A = np.column_stack([e, e * n, n]); a = np.linalg.lstsq(A, x, rcond=None)[0]; B = np.column_stack([n, e, e * e]); b = np.linalg.lstsq(B, y, rcond=None)[0]; print([round(float(v), 3) for v in (*a, *b)], "worst error m", round(float(max(abs(A @ a - x).max(), abs(B @ b - y).max())), 2))
