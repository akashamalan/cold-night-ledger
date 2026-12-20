"""Approximate district centres from the supplied ledger. Group locality suffixes."""
# district: (state or UT, latitude, longitude)
PLACES = {
    "Saran": ("Bihar", 25.78, 84.73),
    "Gaya": ("Bihar", 24.80, 85.00),
    "Moradabad": ("Uttar Pradesh", 28.84, 78.77),
    "Tehri Garhwal": ("Uttarakhand", 30.38, 78.43),
    "Tarn Taran": ("Punjab", 31.45, 74.93),
    "Uttarkashi": ("Uttarakhand", 31.04, 78.75),
    "Kanpur Nagar": ("Uttar Pradesh", 26.45, 80.35),
    "Chhatarpur": ("Madhya Pradesh", 24.92, 79.58),
    "Pilibhit": ("Uttar Pradesh", 28.63, 79.80),
    "Una": ("Himachal Pradesh", 31.47, 76.27),
    "Srinagar": ("Jammu & Kashmir", 34.08, 74.8),
    "North Delhi": ("Delhi", 28.84, 77.13),
    "West Delhi": ("Delhi", 28.63, 77.13),
    "Patiala": ("Punjab", 30.34, 76.39),
    "Bahraich": ("Uttar Pradesh", 27.57, 81.60),
}
HILLS = {"Tehri Garhwal", "Uttarkashi", "Srinagar"}
STATES = sorted({p[0] for p in PLACES.values()})
