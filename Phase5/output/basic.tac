   1  (:=, #3, 500, )             ; return address for main
   2  (JP, 4, , )                 ; call main
   3  (HALT, , , )
; ---- function main ----
   4  (:=, #10, 100, )            ; count = 10
   5  (:=, #2.5, 101, )           ; rate = 2.5
   6  (:=, #true, 112, )          ; ready = true
   7  (:=, #"NovaScript+", 113, ) ; title = "NovaScript+"
   8  (*, 100, #2, 501)           ; t501 = count * 2
   9  (+, 501, #5, 502)           ; t502 = t501 + 5
  10  (:=, 502, 114, )            ; total = t502
  11  (PRINT, 114, , )            ; print total
  12  (PRINT, 113, , )            ; print title
  13  (JP, @500, , )              ; return from main
