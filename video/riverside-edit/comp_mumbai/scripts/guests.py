"""Guests of the Offstage Mumbai compilation (their Mumbai answers) and the source windows their clips come from."""
D = "C:/Users/USER/Downloads/Telegram Desktop/"
GUESTS = {
    "sumit":    dict(src=D + "riverside_sumit_gupta_raw_video_cfr_nidhi_tripathi's_st_0019.mp4", name="SUMIT GUPTA", org="CoinDCX",
                     face=(720, 360)),
    "ashish":   dict(src=D + "riverside_ashish_singhal_co_raw_video_cfr_nidhi_tripathi's_st_0024.mp4", name="ASHISH SINGHAL", org="CoinSwitch",
                     face=(680, 270)),
    "adithya":  dict(src=D + "riverside_adithya_starkware_raw_video_cfr_nidhi_tripathi's_st_1800.mp4", name="ADITHYA", org="Starkware",
                     face=(600, 290)),
    "denver":   dict(src=D + "riverside_denver_raw-video-cfr_nidhi_tripathi's st_0017.mp4", name="DENVER", org="Devfolio",
                     face=(580, 400)),
    "tajinder": dict(src=D + "riverside_tajinder_virk_raw_video_cfr_nidhi_tripathi's_st_2560.mp4", name="TAJINDER VIRK", org="BlockMaze",
                     face=(640, 240)),
    "seker":    dict(src=D + "riverside_seker_raw-video-cfr_nidhi_tripathi's st_6186.mp4", name="SB SEKER", org="Binance",
                     face=(660, 320)),
    "kashif":   dict(src=D + "riverside_kashif_raza_raw_video_cfr_nidhi_tripathi's_st_9827.mp4", name="KASHIF RAZA", org="Bitinning",
                     face=(650, 300)),
    "edul":     dict(src=D + "riverside_edul_patel_raw_video_cfr_nidhi_tripathi's_st_1874.mp4", name="EDUL PATEL", org="Mudrex",
                     face=(690, 330)),
}
# source window per guest (seconds) that holds every clip used; audio is denoised over this window only
WIN = {"sumit": (1528.0, 1612.0), "ashish": (1784.0, 1838.0), "adithya": (1226.0, 1345.0),
       "denver": (2380.0, 2600.0), "tajinder": (2070.0, 2094.0), "seker": (1770.0, 1800.0),
       "kashif": (1018.0, 1036.0), "edul": (1494.0, 1548.0)}
