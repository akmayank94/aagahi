"""Pure helpers of the website downloader (the browser part needs a person for the captcha)."""

from aagahi.backfill_web import check_filename, norm, pick_option, row_year, search_term


def test_names_match_despite_spacing():
    opts = ["Sector-116, Noida - UPPCB", "Sector-125, Noida - UPPCB", "Sector-62, Noida - IMD"]
    assert pick_option(opts, "Sector - 125, Noida - UPPCB") == "Sector-125, Noida - UPPCB"
    assert pick_option(["Delhi", "Delhi Cantt"], "Delhi") == "Delhi"
    assert pick_option(["Noida", "Greater Noida"], "Noida") == "Noida"
    assert pick_option(["Alipur, Delhi - DPCC"], "Mundka, Delhi - DPCC") is None
    assert norm("IHBAS, Dilshad Garden, Delhi - CPCB") == norm("IHBAS,Dilshad Garden,Delhi-CPCB")


def test_search_terms():
    assert search_term("Sector - 125, Noida - UPPCB") == "Sector"
    assert search_term("ITO, Delhi - CPCB") == "ITO"
    assert search_term("Dr. Karni Singh Shooting Range, Delhi - DPCC") == "Karni"
    assert search_term("Uttar Pradesh") == "Uttar"


def test_row_year():
    assert row_year("Delhi\tDelhi\tAnand Vihar, Delhi - DPCC\t15 Minutes\t2024\t") == 2024
    assert row_year("no data") is None


def test_check_filename():
    good = "Raw_Data_2024_site_301_anand_vihar_delhi_dpcc_15M_3.csv"
    assert check_filename(good, 2024, "site_301") == ""
    assert "site_302" in check_filename(good, 2024, "site_302")
    assert "2023" in check_filename(good, 2023, "site_301")
