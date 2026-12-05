# PREPARADO, NO EJECUTADO. Solo tras resolucion del corte #871/#872 y cierre de todas las puertas.
# Desde V:\masseffect\me1-sw2. No ejecutar con una prueba activa.
# batch.json tiene SHA completos verificados; la guia esta en out/t3450/GUIA-MATINAL.txt.
# out/t3472/tools/sw2_ftp conserva sin cambios e4/t3284-final-runs:tools/sw2_ftp.
python out/t3472/tools/sw2_ftp put-batch out/t3472/batch.json --receipt out/t3472/upload-receipt.json --attempts 1
# El lote verifica OFF, SIZE, inventario y archiva inactivos por RNFR/RNTO.
# Si falla, conservar recibo/error y no continuar a una prueba.
