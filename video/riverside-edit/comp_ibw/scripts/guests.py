"""Guests of the first Offstage compilation (IBW answers) and the source windows their clips come from."""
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
    "edul":     dict(src=D + "riverside_edul_patel_raw_video_cfr_nidhi_tripathi's_st_1874.mp4", name="EDUL PATEL", org="Mudrex",
                     face=(690, 330)),
}
# source window per guest (seconds) that holds every clip used; audio is denoised over this window only
WIN = {"sumit": (1446.0, 1522.0), "ashish": (1684.0, 1764.0), "adithya": (1136.0, 1208.0),
       "denver": (2190.0, 2285.0), "tajinder": (1988.0, 2056.0), "seker": (1736.0, 1764.0),
       "edul": (1360.0, 1470.0)}
