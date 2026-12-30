   1  (:=, #100000, 500, )        ; stack for recursion
   2  (:=, #4, 508, )             ; return address for main
   3  (JP, 57, , )                ; call main
   4  (HALT, , , )
; ---- function add ----
   5  (+, 100, 101, 509)          ; t509 = a + b
   6  (:=, 509, 502, )            ; ret_add = t509
   7  (JP, @501, , )              ; return from add
; ---- function average ----
   8  (:=, 102, 100, )            ; a = a
   9  (:=, 103, 101, )            ; b = b
  10  (:=, #12, 501, )            ; return address for add
  11  (JP, 5, , )                 ; call add
  12  (:=, 502, 510, )            ; t510 = ret_add
  13  (ITOF, 510, 511, )          ; t511 = float(t510)
  14  (/, 511, #2.0, 512)         ; t512 = t511 / 2.0
  15  (:=, 512, 504, )            ; ret_average = t512
  16  (JP, @503, , )              ; return from average
; ---- function factorial ----
  17  (<=, 104, #1, 513)          ; t513 = n <= 1
  18  (JPF, 513, 21, )            ; if not t513 goto 21
  19  (:=, #1, 506, )             ; ret_factorial = 1
  20  (JP, @505, , )              ; return from factorial
  21  (:=, 104, 514, )            ; t514 = n
  22  (-, 104, #1, 515)           ; t515 = n - 1
  23  (:=, 515, 516, )            ; t516 = t515
  24  (:=, 104, @500, )           ; push
  25  (+, 500, #1, 500)           ; push
  26  (:=, 505, @500, )           ; push
  27  (+, 500, #1, 500)           ; push
  28  (:=, 513, @500, )           ; push
  29  (+, 500, #1, 500)           ; push
  30  (:=, 514, @500, )           ; push
  31  (+, 500, #1, 500)           ; push
  32  (:=, 515, @500, )           ; push
  33  (+, 500, #1, 500)           ; push
  34  (:=, 516, @500, )           ; push
  35  (+, 500, #1, 500)           ; push
  36  (:=, 516, 104, )            ; n = t516
  37  (:=, #39, 505, )            ; return address for factorial
  38  (JP, 17, , )                ; call factorial
  39  (-, 500, #1, 500)           ; pop
  40  (:=, @500, 516, )           ; pop
  41  (-, 500, #1, 500)           ; pop
  42  (:=, @500, 515, )           ; pop
  43  (-, 500, #1, 500)           ; pop
  44  (:=, @500, 514, )           ; pop
  45  (-, 500, #1, 500)           ; pop
  46  (:=, @500, 513, )           ; pop
  47  (-, 500, #1, 500)           ; pop
  48  (:=, @500, 505, )           ; pop
  49  (-, 500, #1, 500)           ; pop
  50  (:=, @500, 104, )           ; pop
  51  (:=, 506, 517, )            ; t517 = ret_factorial
  52  (*, 514, 517, 518)          ; t518 = t514 * t517
  53  (:=, 518, 506, )            ; ret_factorial = t518
  54  (JP, @505, , )              ; return from factorial
; ---- function greet ----
  55  (PRINT, #"hello from NovaScript+", , ); print "hello from NovaScript+"
  56  (JP, @507, , )              ; return from greet
; ---- function main ----
  57  (:=, #3, 100, )             ; a = 3
  58  (:=, #4, 101, )             ; b = 4
  59  (:=, #61, 501, )            ; return address for add
  60  (JP, 5, , )                 ; call add
  61  (:=, 502, 519, )            ; t519 = ret_add
  62  (:=, 519, 105, )            ; x = t519
  63  (:=, 105, 104, )            ; n = x
  64  (:=, #66, 505, )            ; return address for factorial
  65  (JP, 17, , )                ; call factorial
  66  (:=, 506, 520, )            ; t520 = ret_factorial
  67  (PRINT, 520, , )            ; print t520
  68  (:=, #10, 102, )            ; a = 10
  69  (:=, #20, 103, )            ; b = 20
  70  (:=, #72, 503, )            ; return address for average
  71  (JP, 8, , )                 ; call average
  72  (:=, 504, 521, )            ; t521 = ret_average
  73  (PRINT, 521, , )            ; print t521
  74  (:=, #76, 507, )            ; return address for greet
  75  (JP, 55, , )                ; call greet
  76  (JP, @508, , )              ; return from main
