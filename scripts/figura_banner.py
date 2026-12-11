"""Figura pequeña que va dentro del banner del README (kit de banners del portfolio)."""
import sys

import pandas as pd

sys.path.insert(0, 'scripts')
from _estilo import C, plt

from mararg import pronostico as P

m = pd.read_parquet('data/processed/mensual.parquet'); y = P.serie(m, 'total', 'Total') / 1000
fig, a = plt.subplots(figsize=(5.4, 3.0))
a.fill_between(y.index, y, color=C['economia-azul'], alpha=.12)
a.plot(y.index, y, color=C['economia-azul'], lw=.9, alpha=.8)
a.plot(y.index, y.rolling(12).mean(), color=C['ia'], lw=2.4)
a.axvline(pd.Timestamp('2020-01-01'), color='#64748b', ls=':', lw=1)
for s in a.spines.values(): s.set_visible(False)
a.set_yticks([]); a.tick_params(axis='x', labelsize=10); a.grid(False)
a.set_xlim(y.index[0], y.index[-1]); a.set_ylim(0, y.max() * 1.05)
a.text(.02, .95, 'miles de t / mes · 2010-2026', transform=a.transAxes, fontsize=10, color='#94a3b8', va='top')
fig.tight_layout(); fig.savefig("assets/banner-figura.png", dpi=200)
