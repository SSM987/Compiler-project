   1  (:=, #3, 500, )             ; return address for main
   2  (JP, 4, , )                 ; call main
   3  (HALT, , , )
; ---- function main ----
   4  (INPUT, 100, , )            ; input score
   5  (>=, 100, #90, 501)         ; t501 = score >= 90
   6  (JPF, 501, 9, )             ; if not t501 goto 9
   7  (PRINT, #"A", , )           ; print "A"
   8  (JP, 18, , )                ; goto 18
   9  (>=, 100, #80, 502)         ; t502 = score >= 80
  10  (JPF, 502, 13, )            ; if not t502 goto 13
  11  (PRINT, #"B", , )           ; print "B"
  12  (JP, 18, , )                ; goto 18
  13  (>=, 100, #70, 503)         ; t503 = score >= 70
  14  (JPF, 503, 17, )            ; if not t503 goto 17
  15  (PRINT, #"C", , )           ; print "C"
  16  (JP, 18, , )                ; goto 18
  17  (PRINT, #"F", , )           ; print "F"
  18  (:=, #0, 101, )             ; i = 0
  19  (<, 101, #100, 504)         ; t504 = i < 100
  20  (JPF, 504, 32, )            ; if not t504 goto 32
  21  (+, 101, #1, 505)           ; t505 = i + 1
  22  (:=, 505, 101, )            ; i = t505
  23  (%, 101, #2, 506)           ; t506 = i % 2
  24  (==, 506, #0, 507)          ; t507 = t506 == 0
  25  (JPF, 507, 27, )            ; if not t507 goto 27
  26  (JP, 19, , )                ; goto 19
  27  (>, 101, #15, 508)          ; t508 = i > 15
  28  (JPF, 508, 30, )            ; if not t508 goto 30
  29  (JP, 32, , )                ; goto 32
  30  (PRINT, 101, , )            ; print i
  31  (JP, 19, , )                ; goto 19
  32  (JP, @500, , )              ; return from main
