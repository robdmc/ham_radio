import ctypes as C, numpy as np
L=C.CDLL("libcodec2.so.1.2"); L.freedv_open.restype=C.c_void_p
f=C.c_void_p(L.freedv_open(12))
for n in "get_bits_per_modem_frame get_n_tx_modem_samples get_n_nom_modem_samples get_n_max_modem_samples get_n_tx_preamble_modem_samples get_n_tx_postamble_modem_samples get_modem_sample_rate nin".split():
    print(n,getattr(L,"freedv_"+n)(f))
