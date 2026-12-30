   1  (:=, #3, 500, )             ; return address for main
   2  (JP, 4, , )                 ; call main
   3  (HALT, , , )
; ---- function main ----
   4  (*, 102, 103, 501)          ; t501 = c * d
   5  (+, 101, 501, 502)          ; t502 = b + t501
   6  (:=, 502, 100, )            ; a = t502
   7  (JP, @500, , )              ; return from main
