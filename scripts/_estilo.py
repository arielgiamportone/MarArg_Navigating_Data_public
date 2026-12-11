"""Estilo común de las gráficas de los README (paleta de arielgiamportone.github.io, fondo oscuro)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FONDO, BORDE, TXT, TXT2 = "#0b1120", "#1f2a3c", "#e2e8f0", "#94a3b8"
C = {"ia": "#a78bfa", "software": "#60a5fa", "sector-publico": "#34d399", "economia-azul": "#22d3ee", "ambar": "#fbbf24", "rojo": "#f87171"}
plt.rcParams.update({"font.family": "Inter", "font.size": 13, "text.color": TXT, "axes.labelcolor": TXT2,
                     "xtick.color": TXT2, "ytick.color": TXT2, "axes.edgecolor": BORDE, "figure.facecolor": FONDO,
                     "axes.facecolor": FONDO, "savefig.facecolor": FONDO, "legend.frameon": False})
def ejes(a, titulo=None):
    a.grid(color=BORDE, lw=1)
    for s in ("top", "right"): a.spines[s].set_visible(False)
    if titulo: a.set_title(titulo, loc="left", fontweight="bold", pad=10)
def guardar(fig, ruta, nota=None):
    from PIL import Image
    if nota: fig.text(.01, .01, nota, color="#64748b", fontsize=10.5)
    fig.tight_layout(rect=(0, .04 if nota else 0, 1, 1)); fig.savefig(ruta + ".png", dpi=130)
    Image.open(ruta + ".png").save(ruta + ".webp", quality=90, method=6)
