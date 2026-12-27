# Adds up the output of `fountain rx` over many files, by SNR: found, read, wrong, seconds of signal, computing.   for f in DIR/*.wav; do fountain rx $f; done | awk -f sum.awk
/^SIGNAL/ { s=$3; n[s]++; f[s]+=$7; ok[s]+=$9; wr[s]+=$11; pf[s]+=$20; pt[s]+=$22; if($9==1 && $22==1){ b[s]++; air[s]+=$13; pair[s]+=$23; cpu[s]+=$17 } }
/^OTHER/ { o++; ocpu+=$NF; if($7==1) oread++ }
/^STILL/ { st++; ocpu+=$NF }
/computing per second/ { files++; for(i=1;i<=NF;i++){ if($i=="band:"){tot+=$(i+1)} if($i=="(channels"){ch+=$(i+1)} if($i=="search"){se+=$(i+1)} if($i=="looks"&&$(i-1)=="second"&&$(i+1)+0>0){sl+=$(i+1)} if($i=="reading"){rd+=$(i+1)} if($i=="second"&&$(i+1)=="looks,"){looks+=$(i-1)} } }
END { for(s in n) printf "%4s dB: %3d signals  found %3d (python %3d)  read %3d (python told %3d)  wrong %d  air where both read: ours %.2f python told %.2f  cpu/air %.3f\n", s, n[s], f[s], pf[s], ok[s], pt[s], wr[s], air[s]/b[s], pair[s]/b[s], cpu[s]/air[s];
      printf "others taken up: %d (read %d), still going %d, their cpu %.1f s; second looks %d; per second of band: all %.3f channels %.4f search %.3f looks %.4f reading %.3f\n", o, oread, st, ocpu, looks, tot/files, ch/files, se/files, sl/files, rd/files }
