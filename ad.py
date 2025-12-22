from flask import Flask, render_template, request, redirect
import json
import os
from datetime import datetime

# -------------------- KLASÖR SABİTLEME (ÖNEMLİ) --------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

print("ÇALIŞMA KLASÖRÜ:", os.getcwd())
print("DOSYA KONUMU:", BASE_DIR)

app = Flask(
    __name__,
    static_folder=os.path.join(BASE_DIR, "static"),
    template_folder=os.path.join(BASE_DIR, "templates"),
)

# -------------------- DOSYALAR --------------------
ARAC_DOSYA = os.path.join(BASE_DIR, "bakim_takip.json")
GECMIS_DOSYA = os.path.join(BASE_DIR, "bakim_gecmisi.json")

# -------------------- YARDIMCI FONKSİYONLAR --------------------
def oku(dosya, varsayilan):
    if not os.path.exists(dosya):
        return varsayilan
    try:
        with open(dosya, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return varsayilan

def yaz(dosya, veri):
    with open(dosya, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=4)

def bakima_kalan_km(arac):
    # garanti int
    return int(arac["bakim_araligi"]) - (int(arac["mevcut_km"]) - int(arac["son_bakim_km"]))

# -------------------- SAYFALAR --------------------
@app.route("/")
def index():
    araclar = oku(ARAC_DOSYA, [])

    kritik_sayi = 0
    riskli_sayi = 0

    liste = []
    for a in araclar:
        kalan = bakima_kalan_km(a)

        if kalan <= 0:
            kritik_sayi += 1
        elif kalan <= 1000:
            riskli_sayi += 1

        a2 = dict(a)
        a2["kalan"] = kalan
        liste.append(a2)

    return render_template(
        "index.html",
        araclar=liste,
        kritik_sayi=kritik_sayi,
        riskli_sayi=riskli_sayi
    )

@app.route("/ekle")
def ekle_sayfa():
    araclar = oku(ARAC_DOSYA, [])
    return render_template("ekle.html", araclar=araclar)

@app.route("/ayarlar")
def ayarlar():
    return render_template("ayarlar.html")

@app.route("/gecmis")
def gecmis():
    gecmis_list = oku(GECMIS_DOSYA, [])
    gecmis_list = list(reversed(gecmis_list))  # en yeniler üstte
    return render_template("gecmis.html", kayitlar=gecmis_list)

# -------------------- FORM İŞLEMLERİ --------------------
@app.route("/arac-ekle", methods=["POST"])
def arac_ekle():
    plaka = request.form.get("plaka", "").upper().strip()
    mevcut_km = request.form.get("mevcut_km", "").strip()
    aralik = request.form.get("bakim_araligi", "").strip()

    if not plaka or not mevcut_km.isdigit() or not aralik.isdigit():
        return redirect("/ekle")

    araclar = oku(ARAC_DOSYA, [])

    # aynı plaka varsa ekleme
    if any(a.get("plaka", "").upper() == plaka for a in araclar):
        return redirect("/ekle")

    araclar.append({
        "plaka": plaka,
        "mevcut_km": int(mevcut_km),
        "son_bakim_km": int(mevcut_km),
        "bakim_araligi": int(aralik)
    })

    yaz(ARAC_DOSYA, araclar)
    return redirect("/")

@app.route("/km-guncelle", methods=["POST"])
def km_guncelle():
    plaka = request.form.get("plaka", "").upper().strip()
    yeni_km = request.form.get("yeni_km", "").strip()

    if not plaka or not yeni_km.isdigit():
        return redirect("/ekle#km")

    araclar = oku(ARAC_DOSYA, [])

    bulundu = False
    for a in araclar:
        if a.get("plaka", "").upper() == plaka:
            a["mevcut_km"] = int(yeni_km)
            bulundu = True
            break

    if bulundu:
        yaz(ARAC_DOSYA, araclar)

    return redirect("/")

@app.route("/bakim-yapildi", methods=["POST"])
def bakim_yapildi():
    plaka = request.form.get("plaka", "").upper().strip()
    if not plaka:
        return redirect("/ekle#bakim")

    araclar = oku(ARAC_DOSYA, [])
    gecmis_list = oku(GECMIS_DOSYA, [])

    bulundu = False
    for a in araclar:
        if a.get("plaka", "").upper() == plaka:
            a["son_bakim_km"] = a["mevcut_km"]
            gecmis_list.append({
                "plaka": plaka,
                "km": a["mevcut_km"],
                "tarih": datetime.now().strftime("%d.%m.%Y %H:%M")
            })
            bulundu = True
            break

    if bulundu:
        yaz(ARAC_DOSYA, araclar)
        yaz(GECMIS_DOSYA, gecmis_list)

    return redirect("/")

# -------------------- ÇALIŞTIR --------------------
if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)

