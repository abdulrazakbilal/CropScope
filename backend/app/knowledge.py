"""Short field guide for the diseases the leaf model can name. Indicative only: always follow the product label and
the advice of the local agriculture officer / Krishi Vigyan Kendra (KVK)."""

GUIDE = {
    ("maize", "common rust"): dict(
        name="Common rust", kind="Fungal (Puccinia sorghi)",
        description="Small round to oblong reddish-brown pustules on both sides of the leaf that release rusty powder.",
        symptoms=["Brick-red to brown raised pustules on upper and lower leaf surface", "Leaves yellow and dry early when badly affected"],
        treatment=["Spray a recommended fungicide (for example a mancozeb or propiconazole based product) if pustules are spreading before tasselling",
                   "Follow the label dose and the local agriculture officer's advice"],
        prevention=["Grow tolerant hybrids", "Avoid very late sowing", "Remove and destroy crop residue after harvest"]),
    ("maize", "gray leaf spot"): dict(
        name="Gray leaf spot", kind="Fungal (Cercospora zeae-maydis)",
        description="Narrow rectangular grey to tan lesions that run between the leaf veins, worst in warm humid weather.",
        symptoms=["Rectangular grey-brown spots limited by the veins", "Lesions join and whole leaves dry out"],
        treatment=["Fungicide (strobilurin or triazole based) at early tassel stage if lesions reach the upper leaves", "Follow the label dose"],
        prevention=["Rotate with a non-cereal crop", "Bury or remove residue", "Use tolerant hybrids and avoid dense planting"]),
    ("maize", "leaf blight"): dict(
        name="Leaf blight (northern corn leaf blight)", kind="Fungal (Exserohilum turcicum)",
        description="Long cigar-shaped grey-green to tan lesions, often several centimetres long.",
        symptoms=["Cigar-shaped lesions on lower leaves first, moving upward", "Heavy attack dries whole leaves"],
        treatment=["Spray mancozeb or a propiconazole based fungicide when lesions appear on upper leaves", "Follow the label dose"],
        prevention=["Resistant hybrids", "Crop rotation", "Destroy infected residue"]),
    ("potato", "early blight"): dict(
        name="Early blight", kind="Fungal (Alternaria solani)",
        description="Dark brown spots with rings like a target, on older leaves first.",
        symptoms=["Brown spots with concentric rings and a yellow halo", "Older leaves dry and drop"],
        treatment=["Spray mancozeb or chlorothalonil at the first spots and repeat as per label", "Remove badly affected leaves"],
        prevention=["Use certified seed", "Balanced fertiliser, do not starve the crop", "Rotate with non-solanaceous crops"]),
    ("potato", "late blight"): dict(
        name="Late blight", kind="Oomycete (Phytophthora infestans)",
        description="Water-soaked dark patches that spread very fast in cool, wet, cloudy weather; white mould may show under the leaf.",
        symptoms=["Dark greasy lesions on leaves and stems", "White fuzzy growth underneath in humid mornings"],
        treatment=["Act the same day: spray a protective fungicide such as mancozeb and, if the officer advises, a systemic one (metalaxyl or cymoxanil mixes)",
                   "Remove and destroy infected plants"],
        prevention=["Certified seed tubers", "Avoid overhead irrigation late in the day", "Earthing up to protect tubers"]),
    ("rice", "brown spot"): dict(
        name="Brown spot", kind="Fungal (Bipolaris oryzae)",
        description="Oval brown spots with a grey centre; linked to poor soil nutrition and water stress.",
        symptoms=["Oval brown spots with grey centres on leaves and grains", "Seedlings may be weak or die"],
        treatment=["Spray mancozeb or a propiconazole based fungicide if spots spread", "Correct nutrition (potash and nitrogen balance)"],
        prevention=["Treat seed before sowing", "Balanced NPK, add organic manure", "Keep the field from drying out"]),
    ("rice", "leaf blast"): dict(
        name="Leaf blast", kind="Fungal (Magnaporthe oryzae)",
        description="Spindle or diamond shaped spots with grey centres and brown edges; spreads fast with heavy nitrogen and cloudy humid weather.",
        symptoms=["Diamond-shaped spots with grey centre", "Many spots join and the leaf dries (burnt look)"],
        treatment=["Spray tricyclazole or another blast fungicide recommended locally, early", "Stop extra nitrogen top-dressing until it is under control"],
        prevention=["Resistant varieties", "Split nitrogen, avoid excess", "Seed treatment and clean bunds"]),
    ("rice", "hispa"): dict(
        name="Rice hispa (insect damage)", kind="Insect pest (Dicladispa armigera)",
        description="Beetles and grubs scrape the leaf, leaving white parallel streaks and dried tips. This is a pest, not a fungus.",
        symptoms=["White streaks along the leaf and torn, dry tips", "Adult beetles visible on leaves"],
        treatment=["Clip and destroy affected leaf tips in nurseries", "Use the insecticide recommended by the local agriculture office if damage is high"],
        prevention=["Avoid excess nitrogen", "Remove weeds on bunds", "Do not plant very densely"]),
    ("wheat", "brown rust"): dict(
        name="Brown (leaf) rust", kind="Fungal (Puccinia triticina)",
        description="Small round orange-brown pustules scattered on the leaf surface.",
        symptoms=["Scattered orange-brown pustules on leaves", "Leaves dry early, shrivelled grain"],
        treatment=["Spray propiconazole or tebuconazole at the first pustules, as per label", "Repeat only if the officer advises"],
        prevention=["Resistant varieties", "Timely sowing", "Remove volunteer wheat plants"]),
    ("wheat", "yellow rust"): dict(
        name="Yellow (stripe) rust", kind="Fungal (Puccinia striiformis)",
        description="Yellow powdery stripes along the leaf veins, favoured by cool, humid weather.",
        symptoms=["Yellow stripes of pustules running along the leaf", "Yellow powder rubs off on fingers"],
        treatment=["Spray propiconazole or tebuconazole early, as per label", "Report to the local agriculture office: it can spread to many fields"],
        prevention=["Resistant varieties", "Avoid very early sowing", "Do not over-irrigate in cool weather"]),
}

# words in a model label -> key used above
ALIASES = {"northern": "", "corn": "maize", "grey": "gray", "stripe": "yellow", "leaf rust": "brown rust",
           "blast": "leaf blast"}


def guide_key(crop, disease):
    """crop and disease are lower-case. Returns the key of the matching GUIDE entry or None."""
    d = " ".join(disease.split())
    for k, v in ALIASES.items():
        if k in d and k not in ("corn",):
            d = d.replace(k, v).strip()
    d = " ".join(d.split())
    if (crop, d) in GUIDE:
        return (crop, d)
    for (c, name) in GUIDE:
        if c == crop and (name in d or d in name) and d:
            return (c, name)
    return None


def lookup(crop, disease):
    """Returns a guide entry or None."""
    k = guide_key(crop, disease)
    return GUIDE[k] if k else None
