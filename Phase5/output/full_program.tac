   1  (:=, #3, 505, )             ; return address for main
   2  (JP, 52, , )                ; call main
   3  (HALT, , , )
; ---- function isPrime ----
   4  (<, 152, #2, 506)           ; t506 = n < 2
   5  (JPF, 506, 8, )             ; if not t506 goto 8
   6  (:=, #false, 501, )         ; ret_isPrime = false
   7  (JP, @500, , )              ; return from isPrime
   8  (:=, #2, 153, )             ; d = 2
   9  (*, 153, 153, 507)          ; t507 = d * d
  10  (<=, 507, 152, 508)         ; t508 = t507 <= n
  11  (JPF, 508, 20, )            ; if not t508 goto 20
  12  (%, 152, 153, 509)          ; t509 = n % d
  13  (==, 509, #0, 510)          ; t510 = t509 == 0
  14  (JPF, 510, 17, )            ; if not t510 goto 17
  15  (:=, #false, 501, )         ; ret_isPrime = false
  16  (JP, @500, , )              ; return from isPrime
  17  (+, 153, #1, 511)           ; t511 = d + 1
  18  (:=, 511, 153, )            ; d = t511
  19  (JP, 9, , )                 ; goto 9
  20  (:=, #true, 501, )          ; ret_isPrime = true
  21  (JP, @500, , )              ; return from isPrime
; ---- function max ----
  22  (>, 154, 155, 512)          ; t512 = a > b
  23  (JPF, 512, 27, )            ; if not t512 goto 27
  24  (:=, 154, 503, )            ; ret_max = a
  25  (JP, @502, , )              ; return from max
  26  (JP, 29, , )                ; goto 29
  27  (:=, 155, 503, )            ; ret_max = b
  28  (JP, @502, , )              ; return from max
  29  (JP, @502, , )              ; return from max
; ---- function collect ----
  30  (:=, #0, 151, )             ; found = 0
  31  (:=, #2, 157, )             ; n = 2
  32  (<=, 157, 156, 513)         ; t513 = n <= upTo
  33  (JPF, 513, 51, )            ; if not t513 goto 51
  34  (:=, 157, 152, )            ; n = n
  35  (:=, #37, 500, )            ; return address for isPrime
  36  (JP, 4, , )                 ; call isPrime
  37  (:=, 501, 514, )            ; t514 = ret_isPrime
  38  (JPF, 514, 48, )            ; if not t514 goto 48
  39  (>=, 151, #0, 515)          ; t515 = found >= 0
  40  (JPF, 515, 43, )            ; if not t515 goto 43
  41  (<, 151, #50, 516)          ; t516 = found < 50
  42  (JPT, 516, 44, )            ; if t516 goto 44
  43  (ERR, #"line 32: index out of bounds for 'primes'", , )
  44  (+, #101, 151, 517)         ; address of primes[found]
  45  (:=, 157, @517, )           ; *t517 = n
  46  (+, 151, #1, 518)           ; t518 = found + 1
  47  (:=, 518, 151, )            ; found = t518
  48  (+, 157, #1, 519)           ; t519 = n + 1
  49  (:=, 519, 157, )            ; n = t519
  50  (JP, 32, , )                ; goto 32
  51  (JP, @504, , )              ; return from collect
; ---- function main ----
  52  (PRINT, #"Enter a limit:", , ); print "Enter a limit:"
  53  (INPUT, 100, , )            ; input limit
  54  (:=, 100, 156, )            ; upTo = limit
  55  (:=, #57, 504, )            ; return address for collect
  56  (JP, 30, , )                ; call collect
  57  (:=, #0, 158, )             ; best = 0
  58  (:=, #0, 520, )             ; index_p = 0
  59  (<, 520, #50, 521)          ; t521 = index_p < 50
  60  (JPF, 521, 71, )            ; if not t521 goto 71
  61  (+, #101, 520, 522)         ; t522 = 101 + index_p
  62  (:=, @522, 159, )           ; p = *t522
  63  (:=, 158, 154, )            ; a = best
  64  (:=, 159, 155, )            ; b = p
  65  (:=, #67, 502, )            ; return address for max
  66  (JP, 22, , )                ; call max
  67  (:=, 503, 523, )            ; t523 = ret_max
  68  (:=, 523, 158, )            ; best = t523
  69  (+, 520, #1, 520)           ; index_p = index_p + 1
  70  (JP, 59, , )                ; goto 59
  71  (PRINT, #"largest prime found:", , ); print "largest prime found:"
  72  (PRINT, 158, , )            ; print best
  73  (:=, 151, 160, )            ; scoped = found
  74  (PRINT, 160, , )            ; print scoped
  75  (JP, @505, , )              ; return from main
