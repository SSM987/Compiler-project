   1  (:=, #3, 504, )             ; return address for main
   2  (JP, 26, , )                ; call main
   3  (HALT, , , )
; ---- function mean ----
   4  (ITOF, 106, 505, )          ; t505 = float(count)
   5  (:=, 505, 107, )            ; n = t505
   6  (/, 105, 107, 506)          ; t506 = total / n
   7  (:=, 506, 501, )            ; ret_mean = t506
   8  (JP, @500, , )              ; return from mean
; ---- function sumScores ----
   9  (:=, #0, 108, )             ; sum = 0
  10  (:=, #0, 109, )             ; i = 0
  11  (<, 109, #4, 507)           ; t507 = i < 4
  12  (JPF, 507, 24, )            ; if not t507 goto 24
  13  (>=, 109, #0, 508)          ; t508 = i >= 0
  14  (JPF, 508, 17, )            ; if not t508 goto 17
  15  (<, 109, #4, 509)           ; t509 = i < 4
  16  (JPT, 509, 18, )            ; if t509 goto 18
  17  (ERR, #"line 15: index out of bounds for 'scores'", , )
  18  (+, #101, 109, 510)         ; address of scores[i]
  19  (+, 108, @510, 511)         ; t511 = sum + *t510
  20  (:=, 511, 108, )            ; sum = t511
  21  (+, 109, #1, 512)           ; t512 = i + 1
  22  (:=, 512, 109, )            ; i = t512
  23  (JP, 11, , )                ; goto 11
  24  (:=, 108, 503, )            ; ret_sumScores = sum
  25  (JP, @502, , )              ; return from sumScores
; ---- function main ----
  26  (+, #101, #0, 513)          ; address of scores[0]
  27  (:=, #18, @513, )           ; *t513 = 18
  28  (+, #101, #1, 514)          ; address of scores[1]
  29  (:=, #15, @514, )           ; *t514 = 15
  30  (+, #101, #2, 515)          ; address of scores[2]
  31  (:=, #20, @515, )           ; *t515 = 20
  32  (+, #101, #3, 516)          ; address of scores[3]
  33  (:=, #17, @516, )           ; *t516 = 17
  34  (:=, #36, 502, )            ; return address for sumScores
  35  (JP, 9, , )                 ; call sumScores
  36  (:=, 503, 517, )            ; t517 = ret_sumScores
  37  (ITOF, 517, 518, )          ; t518 = float(t517)
  38  (:=, 518, 110, )            ; total = t518
  39  (:=, 110, 105, )            ; total = total
  40  (:=, #4, 106, )             ; count = 4
  41  (:=, #43, 500, )            ; return address for mean
  42  (JP, 4, , )                 ; call mean
  43  (:=, 501, 519, )            ; t519 = ret_mean
  44  (:=, 519, 100, )            ; average = t519
  45  (ITOF, #10, 521, )          ; t521 = float(10)
  46  (>=, 100, 521, 522)         ; t522 = average >= t521
  47  (:=, 522, 520, )            ; t520 = t522
  48  (JPF, 520, 53, )            ; if not t520 goto 53
  49  (ITOF, #0, 523, )           ; t523 = float(0)
  50  (==, 110, 523, 524)         ; t524 = total == t523
  51  (!, 524, , 525)             ; t525 = !t524
  52  (:=, 525, 520, )            ; t520 = t525
  53  (:=, 520, 111, )            ; passed = t520
  54  (JPF, 111, 58, )            ; if not passed goto 58
  55  (:=, #"passed", 112, )      ; average = "passed"
  56  (PRINT, 112, , )            ; print average
  57  (JP, 60, , )                ; goto 60
  58  (:=, #'F', 113, )           ; grade = 'F'
  59  (PRINT, 113, , )            ; print grade
  60  (ITOF, #1, 526, )           ; t526 = float(1)
  61  (+, 100, 526, 527)          ; t527 = average + t526
  62  (PRINT, 527, , )            ; print t527
  63  (JP, @504, , )              ; return from main
