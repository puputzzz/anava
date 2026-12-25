import os
import glob
import pandas as pd

# ---------------------------------------------------------
# 1. AMBIL DATA (Pilih salah satu: Git Clone atau Input Kaggle)
# ---------------------------------------------------------
# Jika internet di Kaggle aktif (Session Options -> Internet: On),
# jalankan baris berikut untuk clone langsung ke /kaggle/working:
!git clone --depth 1 https://github.com/Power-Lab/data-indonesia-2025.git /kaggle/working/data-indonesia-2025

# Path dasar (ubah jika kamu upload ZIP sendiri ke /kaggle/input/)
BASE_DIR = "/kaggle/working/data-indonesia-2025"
SCENARIO = "2030"  # bisa diganti ke "2035"

# ---------------------------------------------------------
# 2. FUNGSI MEMBACA & MENGGABUNGKAN CSV
# ---------------------------------------------------------
def load_and_combine(pattern, source_label):
    files = glob.glob(os.path.join(BASE_DIR, "**", pattern), recursive=True)
    filtered = [f for f in files if SCENARIO in f]
    if not filtered:
        filtered = files

    dfs = []
    for f in filtered:
        try:
            df = pd.read_csv(f)
            parts = os.path.normpath(f).split(os.sep)
            region = parts[-2] if len(parts) >= 2 else "Unknown"
            df["Region"] = region
            df["Source_System"] = source_label
            dfs.append(df)
        except Exception as e:
            print(f"Gagal membaca {f}: {e}")

    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

df_main = load_and_combine("generators.csv", "PLN / Main Grid")
df_ip = load_and_combine("ip_generators.csv", "Captive / Industri")

df_all = pd.concat([df_main, df_ip], ignore_index=True)

print(f"Total baris gabungan: {len(df_all)}")
print("Kolom yang tersedia:", df_all.columns.tolist())

# ---------------------------------------------------------
# 3. DETEKSI KOLOM & KLASIFIKASI EBT vs FOSIL
# ---------------------------------------------------------
cap_col = next((c for c in ["Existing_Cap_MW", "Max_Cap_MW", "Cap_MW", "capacity_mw"] if c in df_all.columns), None)
tech_col = next((c for c in ["Resource", "Fuel", "Technology", "technology"] if c in df_all.columns), None)

if cap_col is None or tech_col is None:
    raise ValueError(
        f"Kolom tidak terdeteksi otomatis. Sesuaikan cap_col & tech_col dari list ini: {df_all.columns.tolist()}"
    )

def classify_energy(val):
    val = str(val).lower()
    renewable_keywords = [
        "solar", "pv", "wind", "hydro", "geothermal", "bio", "biomass",
        "biogas", "waste", "ebt", "plts", "pltb", "plta", "pltp", "pltbm"
    ]
    return "EBT (Renewable)" if any(k in val for k in renewable_keywords) else "Fosil (Coal/Gas/Oil)"

df_all["Category"] = df_all[tech_col].apply(classify_energy)
df_all[cap_col] = pd.to_numeric(df_all[cap_col], errors="coerce").fillna(0)

# ---------------------------------------------------------
# 4. AGREGASI & SIMPAN HASIL KE /kaggle/working/
# ---------------------------------------------------------
# Tabel 1: Ringkasan EBT vs Fosil per Wilayah (dalam GW)
summary_region = (
    df_all.groupby(["Region", "Category"])[cap_col]
    .sum()
    .unstack(fill_value=0) / 1000.0
)
summary_region["Total_GW"] = summary_region.sum(axis=1)
if "EBT (Renewable)" in summary_region.columns:
    summary_region["Persen_EBT"] = (summary_region["EBT (Renewable)"] / summary_region["Total_GW"] * 100).round(2)

summary_region = summary_region.sort_values("Total_GW", ascending=False).round(2)

# Tabel 2: Ringkasan PLN vs Captive/Industri per Wilayah (dalam GW)
summary_system = (
    df_all.groupby(["Region", "Source_System", "Category"])[cap_col]
    .sum()
    .unstack(fill_value=0) / 1000.0
).round(2)

# Export ke /kaggle/working/ (bisa langsung di-download di panel kanan Kaggle)
out_region = f"/kaggle/working/ringkasan_ebt_vs_fosil_{SCENARIO}.csv"
out_system = f"/kaggle/working/ringkasan_pln_vs_captive_{SCENARIO}.csv"
out_raw = f"/kaggle/working/data_gabungan_mentah_{SCENARIO}.csv"

summary_region.to_csv(out_region)
summary_system.to_csv(out_system)
df_all.to_csv(out_raw, index=False)

print("\n=== Ringkasan per Wilayah (GW) ===")
display(summary_region)

print("\n=== Ringkasan PLN vs Captive (GW) ===")
display(summary_system)

print(f"\nFile tersimpan:\n- {out_region}\n- {out_system}\n- {out_raw}")