import pandas as pd

# Daftar kata kunci untuk 4 wilayah yang diinginkan (huruf kecil semua)
target_keywords = {
    "jawa": "Jawa & Bali",
    "java": "Jawa & Bali",
    "bali": "Jawa & Bali",
    "sumatra": "Sumatra",
    "sumatera": "Sumatra",
    "kalimantan": "Kalimantan",
    "sulawesi": "Sulawesi"
}

# Fungsi untuk memetakan nama folder ke nama wilayah yang rapi
def map_region(raw_region):
    r_lower = str(raw_region).lower()
    for key, clean_name in target_keywords.items():
        if key in r_lower:
            return clean_name
    return None

# Terapkan filter pada df_all yang sudah ada
df_filtered = df_all.copy()
df_filtered["Region_Clean"] = df_filtered["Region"].apply(map_region)

# Buang wilayah lain (Papua, Maluku, Nusa Tenggara, dll.)
df_filtered = df_filtered.dropna(subset=["Region_Clean"])

# Cek apakah keempat wilayah berhasil tertangkap
print("Wilayah yang berhasil difilter:", df_filtered["Region_Clean"].unique().tolist())
print("Total baris setelah filter:", len(df_filtered))

# ---------------------------------------------------------
# AGREGASI ULANG KHUSUS 4 WILAYAH (dalam GW)
# ---------------------------------------------------------
# Tabel 1: EBT vs Fosil per Wilayah
summary_4_region = (
    df_filtered.groupby(["Region_Clean", "Category"])[cap_col]
    .sum()
    .unstack(fill_value=0) / 1000.0
)
summary_4_region["Total_GW"] = summary_4_region.sum(axis=1)

if "EBT (Renewable)" in summary_4_region.columns:
    summary_4_region["Persen_EBT"] = (
        summary_4_region["EBT (Renewable)"] / summary_4_region["Total_GW"] * 100
    ).round(2)

summary_4_region = summary_4_region.sort_values("Total_GW", ascending=False).round(2)

# Tabel 2: PLN vs Captive/Industri di 4 Wilayah
summary_4_system = (
    df_filtered.groupby(["Region_Clean", "Source_System", "Category"])[cap_col]
    .sum()
    .unstack(fill_value=0) / 1000.0
).round(2)

# Simpan ke /kaggle/working/ agar bisa langsung didownload
out_reg = f"/kaggle/working/ringkasan_4wilayah_ebt_vs_fosil_{SCENARIO}.csv"
out_sys = f"/kaggle/working/ringkasan_4wilayah_pln_vs_captive_{SCENARIO}.csv"
out_raw = f"/kaggle/working/data_gabungan_4wilayah_{SCENARIO}.csv"

summary_4_region.to_csv(out_reg)
summary_4_system.to_csv(out_sys)
df_filtered.to_csv(out_raw, index=False)

print("\n=== Ringkasan 4 Wilayah (GW) ===")
display(summary_4_region)

print("\n=== Ringkasan PLN vs Captive - 4 Wilayah (GW) ===")
display(summary_4_system)

print(f"\nFile baru tersimpan di /kaggle/working/:\n- {out_reg}\n- {out_sys}\n- {out_raw}")