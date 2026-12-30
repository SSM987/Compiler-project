   1  (:=, #3, 500, )             ; return address for main
   2  (JP, 4, , )                 ; call main
   3  (HALT, , , )
; ---- function main ----
   4  (:=, #0, 105, )             ; i = 0
   5  (<, 105, #5, 501)           ; t501 = i < 5
   6  (JPF, 501, 18, )            ; if not t501 goto 18
   7  (>=, 105, #0, 502)          ; t502 = i >= 0
   8  (JPF, 502, 11, )            ; if not t502 goto 11
   9  (<, 105, #5, 503)           ; t503 = i < 5
  10  (JPT, 503, 12, )            ; if t503 goto 12
  11  (ERR, #"line 7: index out of bounds for 'data'", , )
  12  (+, #100, 105, 504)         ; address of data[i]
  13  (*, 105, 105, 505)          ; t505 = i * i
  14  (:=, 505, @504, )           ; *t504 = t505
  15  (+, 105, #1, 506)           ; t506 = i + 1
  16  (:=, 506, 105, )            ; i = t506
  17  (JP, 5, , )                 ; goto 5
  18  (:=, #0, 106, )             ; sum = 0
  19  (:=, #0, 507, )             ; index_item = 0
  20  (<, 507, #5, 508)           ; t508 = index_item < 5
  21  (JPF, 508, 28, )            ; if not t508 goto 28
  22  (+, #100, 507, 509)         ; t509 = 100 + index_item
  23  (:=, @509, 108, )           ; item = *t509
  24  (+, 106, 108, 510)          ; t510 = sum + item
  25  (:=, 510, 106, )            ; sum = t510
  26  (+, 507, #1, 507)           ; index_item = index_item + 1
  27  (JP, 20, , )                ; goto 20
  28  (PRINT, 106, , )            ; print sum
  29  (:=, #0, 107, )             ; j = 0
  30  (<, 107, #5, 511)           ; t511 = j < 5
  31  (JPF, 511, 87, )            ; if not t511 goto 87
  32  (:=, #0, 105, )             ; i = 0
  33  (-, #5, 107, 512)           ; t512 = 5 - j
  34  (-, 512, #1, 513)           ; t513 = t512 - 1
  35  (<, 105, 513, 514)          ; t514 = i < t513
  36  (JPF, 514, 84, )            ; if not t514 goto 84
  37  (>=, 105, #0, 515)          ; t515 = i >= 0
  38  (JPF, 515, 41, )            ; if not t515 goto 41
  39  (<, 105, #5, 516)           ; t516 = i < 5
  40  (JPT, 516, 42, )            ; if t516 goto 42
  41  (ERR, #"line 20: index out of bounds for 'data'", , )
  42  (+, #100, 105, 517)         ; address of data[i]
  43  (+, 105, #1, 518)           ; t518 = i + 1
  44  (>=, 518, #0, 519)          ; t519 = t518 >= 0
  45  (JPF, 519, 48, )            ; if not t519 goto 48
  46  (<, 518, #5, 520)           ; t520 = t518 < 5
  47  (JPT, 520, 49, )            ; if t520 goto 49
  48  (ERR, #"line 20: index out of bounds for 'data'", , )
  49  (+, #100, 518, 521)         ; address of data[i + 1]
  50  (<, @517, @521, 522)        ; t522 = *t517 < *t521
  51  (JPF, 522, 81, )            ; if not t522 goto 81
  52  (>=, 105, #0, 523)          ; t523 = i >= 0
  53  (JPF, 523, 56, )            ; if not t523 goto 56
  54  (<, 105, #5, 524)           ; t524 = i < 5
  55  (JPT, 524, 57, )            ; if t524 goto 57
  56  (ERR, #"line 22: index out of bounds for 'data'", , )
  57  (+, #100, 105, 525)         ; address of data[i]
  58  (:=, @525, 109, )           ; tmp = *t525
  59  (>=, 105, #0, 526)          ; t526 = i >= 0
  60  (JPF, 526, 63, )            ; if not t526 goto 63
  61  (<, 105, #5, 527)           ; t527 = i < 5
  62  (JPT, 527, 64, )            ; if t527 goto 64
  63  (ERR, #"line 23: index out of bounds for 'data'", , )
  64  (+, #100, 105, 528)         ; address of data[i]
  65  (+, 105, #1, 529)           ; t529 = i + 1
  66  (>=, 529, #0, 530)          ; t530 = t529 >= 0
  67  (JPF, 530, 70, )            ; if not t530 goto 70
  68  (<, 529, #5, 531)           ; t531 = t529 < 5
  69  (JPT, 531, 71, )            ; if t531 goto 71
  70  (ERR, #"line 23: index out of bounds for 'data'", , )
  71  (+, #100, 529, 532)         ; address of data[i + 1]
  72  (:=, @532, @528, )          ; *t528 = *t532
  73  (+, 105, #1, 533)           ; t533 = i + 1
  74  (>=, 533, #0, 534)          ; t534 = t533 >= 0
  75  (JPF, 534, 78, )            ; if not t534 goto 78
  76  (<, 533, #5, 535)           ; t535 = t533 < 5
  77  (JPT, 535, 79, )            ; if t535 goto 79
  78  (ERR, #"line 24: index out of bounds for 'data'", , )
  79  (+, #100, 533, 536)         ; address of data[i + 1]
  80  (:=, 109, @536, )           ; *t536 = tmp
  81  (+, 105, #1, 537)           ; t537 = i + 1
  82  (:=, 537, 105, )            ; i = t537
  83  (JP, 33, , )                ; goto 33
  84  (+, 107, #1, 538)           ; t538 = j + 1
  85  (:=, 538, 107, )            ; j = t538
  86  (JP, 30, , )                ; goto 30
  87  (JP, @500, , )              ; return from main
