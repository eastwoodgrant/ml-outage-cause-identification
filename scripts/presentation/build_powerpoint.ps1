param([Parameter(Mandatory=$true)][string]$Manifest,[switch]$RenderOnly)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$config=Get-Content -LiteralPath $Manifest -Raw -Encoding UTF8 | ConvertFrom-Json
$script:records=New-Object 'System.Collections.Generic.List[object]'
$script:counter=0
function Color([string]$hex) {
    $c=[System.Drawing.ColorTranslator]::FromHtml($hex)
    return [int]($c.R+256*$c.G+65536*$c.B)
}
$blue=Color '#2A78D6';$orange=Color '#EB6834';$purple=Color '#7963AD';$ink=Color '#181818';$gray=Color '#52514E'
function Add-Text($slide,[string]$text,[double]$x,[double]$y,[double]$w,[double]$h,[double]$size=20,[int]$color=$ink,[bool]$bold=$false,[string]$role='body') {
    $script:counter++
    $shape=$slide.Shapes.AddTextbox(1,$x,$y,$w,$h)
    $shape.Name=$role+'_'+$script:counter
    $shape.TextFrame.MarginLeft=0;$shape.TextFrame.MarginRight=0;$shape.TextFrame.MarginTop=0;$shape.TextFrame.MarginBottom=0
    $shape.TextFrame.WordWrap=-1;$shape.TextFrame.AutoSize=0
    $range=$shape.TextFrame.TextRange;$range.Text=$text
    $range.Font.Name='Arial';$range.Font.Size=$size;$range.Font.Color.RGB=$color
    $range.Font.Bold=$(if($bold){-1}else{0})
    $range.ParagraphFormat.SpaceAfter=7
    $bound=[double]$shape.TextFrame2.TextRange.BoundHeight
    $script:records.Add([pscustomobject]@{slide=$slide.SlideIndex;name=$shape.Name;kind='text';role=$role;x=$x;y=$y;width=$w;height=$h;font=$size;text_height=$bound;overflow=($bound -gt ($h+2));text=$text})
}
function Add-Bullets($slide,$items,[double]$x,[double]$y,[double]$w,[double]$h,[double]$size=20,[int]$count=0) {
    if($count -gt 0){$items=@($items | Select-Object -First $count)}
    $text=(@($items | ForEach-Object { [string][char]0x2022+' '+$_ }) -join "`r")
    Add-Text $slide $text $x $y $w $h $size $ink $false 'bullets'
}
function Add-Image($slide,$image,[double]$x,[double]$y,[double]$w,[double]$h) {
    if(-not $image){return}
    $scale=[Math]::Min($w/[double]$image.pixel_width,$h/[double]$image.pixel_height)
    $iw=[double]$image.pixel_width*$scale;$ih=[double]$image.pixel_height*$scale
    $ix=$x+($w-$iw)/2;$iy=$y+($h-$ih)/2
    $pic=$slide.Shapes.AddPicture([string]$image.path,0,-1,$ix,$iy,$iw,$ih)
    $pic.LockAspectRatio=-1;$pic.AlternativeText=[string]$image.alt
    $script:records.Add([pscustomobject]@{slide=$slide.SlideIndex;name=$pic.Name;kind='image';x=$ix;y=$iy;width=$iw;height=$ih;source=[string]$image.path;overflow=$false})
}
function Add-Table($slide,$rows,[double]$x,[double]$y,[double]$w,[double]$h,[double]$size=16,$columnWidths=$null) {
    $nr=@($rows).Count;$nc=@($rows[0]).Count
    $shape=$slide.Shapes.AddTable($nr,$nc,$x,$y,$w,$h);$table=$shape.Table
    if($columnWidths) {for($j=1;$j -le $nc;$j++){$table.Columns.Item($j).Width=[double]$columnWidths[$j-1]}}
    for($i=1;$i -le $nr;$i++) {
        for($j=1;$j -le $nc;$j++) {
            $cell=$table.Cell($i,$j);$cell.Shape.TextFrame.MarginLeft=6;$cell.Shape.TextFrame.MarginRight=5
            $cell.Shape.TextFrame.MarginTop=4;$cell.Shape.TextFrame.MarginBottom=2
            # PowerPoint table cells manage wrapping themselves; these setters reject table frames.
            $tr=$cell.Shape.TextFrame.TextRange;$tr.Text=[string]$rows[$i-1][$j-1]
            $tr.Font.Name='Arial';$tr.Font.Size=$size;$tr.Font.Color.RGB=$ink
            $tr.Font.Bold=$(if($i -eq 1){-1}else{0})
            $tr.ParagraphFormat.Alignment=$(if($j -eq 1){1}else{2})
            $cell.Shape.Fill.ForeColor.RGB=$(if($i -eq 1){Color '#EAF1FA'}elseif($i % 2 -eq 0){Color '#F7F9FC'}else{Color '#FFFFFF'})
            $bh=[double]$cell.Shape.TextFrame2.TextRange.BoundHeight
            $script:records.Add([pscustomobject]@{slide=$slide.SlideIndex;name=($shape.Name+':'+$i+','+$j);kind='cell';role='table';font=$size;text_height=$bh;height=[double]$table.Rows.Item($i).Height;overflow=($bh -gt ([double]$table.Rows.Item($i).Height-5));text=[string]$rows[$i-1][$j-1]})
        }
    }
}
function Caption($slide,[string]$text,[double]$y=470) { Add-Text $slide $text 43 $y 874 34 14 $gray $false 'caption' }
function Add-DataBar($slide,[double]$x,[double]$y,[double]$w,[double]$h,[int]$color,[int]$count) {
    $shape=$slide.Shapes.AddShape(1,$x,$y,$w,$h)
    $shape.Fill.ForeColor.RGB=$color;$shape.Line.Visible=0
    $shape.Name='data_bar_'+$count;$shape.AlternativeText='Flagged observations: '+$count
    $script:records.Add([pscustomobject]@{slide=$slide.SlideIndex;name=$shape.Name;kind='data_bar';x=$x;y=$y;width=$w;height=$h;count=$count;overflow=$false})
}

$app=New-Object -ComObject PowerPoint.Application
$initialPresentations=$app.Presentations.Count
$presentation=$null
try {
    if(-not $RenderOnly) {
        $presentation=$app.Presentations.Add(0)
        $presentation.PageSetup.SlideWidth=960;$presentation.PageSetup.SlideHeight=540
        foreach($s in $config.slides) {
            Write-Output ('BUILD '+$s.index+' '+$s.number+' '+$s.title)
            $slide=$presentation.Slides.Add($presentation.Slides.Count+1,12)
            $slide.FollowMasterBackground=0;$slide.Background.Fill.ForeColor.RGB=Color '#FFFFFF'
            if($s.layout -eq 'cover') {
                $coverTitle=([string]$s.title).Replace(' in Internet'," in`rInternet")
                Add-Text $slide $coverTitle 44 128 870 128 43 $ink $true 'title'
                Add-Text $slide ([string]$s.subtitle) 46 285 825 80 23 $gray $false 'subtitle'
                Add-Text $slide "Michael Kolby and Grant Eastwood`rVIP Fall 2026`rDecember 3, 2026" 46 412 850 85 19 $gray $false 'attribution'
            } else {
                Add-Text $slide ([string]$s.section) 43 16 875 20 11 $blue $false 'section'
                $titleSize=$(if($s.title.Length -gt 48){28}else{32})
                Add-Text $slide ([string]$s.title) 43 43 875 65 $titleSize $ink $true 'title'
                $rule=$slide.Shapes.AddLine(43,111,917,111);$rule.Line.ForeColor.RGB=Color '#DDDDDD';$rule.Line.Weight=.6
                $image=$null;if(@($s.images).Count -gt 0){$image=$s.images[0]}
                switch([string]$s.layout) {
                    'dataset' {
                        Add-Text $slide 'Measurement preparation' 44 135 410 35 22 $ink $true 'subheading'
                        for($j=0;$j -lt 4;$j++) {Add-Text $slide ([string]($j+1)+'. '+[string]$s.bullets[$j]) 44 (184+$j*62) 408 53 19 $ink $false 'preparation_step'}
                        Add-Text $slide 'Cohort funnel' 515 135 402 35 22 $ink $true 'subheading'
                        $rows=$s.tables[0]
                        for($j=1;$j -lt @($rows).Count;$j++) {
                            $color=$(if($j -eq 4){$purple}elseif($j -eq 5){$orange}else{$blue})
                            Add-Text $slide ([string]$rows[$j][0]) 515 (179+($j-1)*54) 103 43 28 $color $true 'cohort_count'
                            Add-Text $slide ([string]$rows[$j][1]) 635 (182+($j-1)*54) 280 43 18 $ink $false 'cohort_label'
                        }
                        Add-Text $slide ([string]$s.takeaway) 44 477 870 28 17 $gray $false 'takeaway'
                    }
                    'question' {
                        Add-Text $slide ([string]$s.question) 44 145 870 88 31 $ink $true 'research_question'
                        Add-Text $slide 'Discover signatures' 44 278 407 35 23 $blue $true 'subheading'
                        Add-Text $slide (([string]$s.bullets[0]) -replace '^Discover signatures: ','') 44 326 407 95 22 $ink
                        Add-Text $slide 'Test cause inference' 504 278 413 35 23 $blue $true 'subheading'
                        Add-Text $slide (([string]$s.bullets[1]) -replace '^Test cause inference: ','') 504 326 413 105 22 $ink
                        Add-Text $slide ([string]$s.takeaway) 44 470 870 34 18 $gray $false 'takeaway'
                    }
                    'text' {
                        Add-Bullets $slide $s.bullets 52 153 850 320 24
                        if($s.number -eq '2'){Caption $slide 'Discovery, geographic transfer and selective investigation support answer different questions.' 475}
                    }
                    'method' {
                        Add-Text $slide ([string]$s.comparison) 44 125 870 38 26 $ink $true 'comparison'
                        Add-Text $slide ([string]$s.bullets[0]) 44 171 870 27 19 $gray
                        Add-Text $slide ([string]$s.bullets[1]) 44 200 870 27 17 $gray
                        Add-Image $slide $image 42 221 875 227
                        Add-Text $slide 'Country focus follows an earlier binary scope comparison (backup B14).' 44 448 870 26 16 $gray
                        Add-Text $slide 'AI disclosure: Michael used Codex; Grant used Claude Code. Source checks and team review remain required.' 44 478 870 24 14 $gray $false 'ai_disclosure'
                    }
                    'features' {
                        Add-Text $slide 'Signals: 7 features' 44 125 292 35 22 $blue $true 'feature_dimensions'
                        Add-Text $slide 'Timing: 4 features' 342 125 283 35 22 $orange $true 'feature_dimensions'
                        Add-Text $slide 'Combined: 11 features' 630 125 290 35 22 $purple $true 'feature_dimensions'
                        Add-Text $slide 'Timing: local start hour (2 cyclic features), daily recurrence and documented duration' 44 170 870 30 18 $gray
                        Add-Image $slide $image 42 201 875 263
                        Caption $slide ([string]$s.caption) 468
                    }
                    'discovery' {
                        $exam=$s.branch_counts.exam;$cable=$s.branch_counts.cable
                        Add-Text $slide 'Exam candidate' 44 127 415 30 22 $blue $true 'branch_title'
                        Add-Text $slide ($exam.total+' observations: '+$exam.target_hits+' confirmed exams, '+$exam.unknown+' unknown') 44 164 415 53 18 $ink
                        Add-Text $slide 'Cable candidate' 504 127 413 30 22 $orange $true 'branch_title'
                        Add-Text $slide ($cable.total+' observations: '+$cable.target_hits+' cable cuts, '+([int]$cable.confirmed-[int]$cable.target_hits)+' other confirmed, '+$cable.unknown+' unknown') 504 164 413 53 18 $ink
                        Add-Image $slide $image 42 213 875 243
                        Caption $slide ([string]$s.caption) 468
                    }
                    'signatures' {
                        Add-Text $slide 'Examination shutdowns' 44 126 415 30 20 $blue $true 'cause_title'
                        Add-Text $slide 'Often large, simultaneous losses' 44 165 415 33 20 $ink $true 'interpretation'
                        Add-Text $slide 'Cable cuts' 504 126 413 30 20 $orange $true 'cause_title'
                        Add-Text $slide 'Typical probing loss exceeds BGP loss' 504 165 413 33 20 $ink $true 'interpretation'
                        Add-Image $slide $image 42 205 875 251
                        Caption $slide ([string]$s.caption) 468
                    }
                    'walkthrough' {
                        Add-Text $slide ([string]$s.bullets[0]) 44 126 870 38 20
                        Add-Image $slide $image 42 168 875 265
                        Add-Text $slide ([string]$s.bullets[2]) 44 443 870 40 17 $gray $false 'walkthrough_steps'
                    }
                    'overlap_metrics' {
                        Add-Text $slide ([string]$s.bullets[0]) 44 126 870 50 20
                        Add-Image $slide $image 40 187 540 222
                        Add-Text $slide 'Signal-only, eight groups' 589 179 328 35 19 $ink $true 'table_title'
                        Add-Table $slide $s.tables[0] 589 224 328 180 15 @(86,96,78,68)
                        Add-Text $slide ([string]$s.caption) 44 432 870 58 18 $gray $false 'qualification'
                    }
                    'heldout' {
                        Add-Text $slide ([string]$s.bullets[0]) 44 126 870 38 21
                        Add-Image $slide $image 35 168 551 292
                        Add-Text $slide 'Timing-only accuracy (%)' 594 174 323 32 19 $ink $true 'table_title'
                        Add-Table $slide $s.tables[0] 592 213 326 170 15 @(110,60,86,70)
                        Add-Text $slide 'Overall weights observations equally. The other rows give equal weight to each cause or country.' 595 400 322 84 17 $gray $false 'definitions'
                    }
                    'supervised' {
                        Add-Text $slide 'Network signals' 44 150 331 32 23 $blue $true 'subheading'
                        Add-Text $slide (([string]$s.bullets[0]) -replace '^Network signals: ','') 44 192 331 85 22 $ink
                        Add-Text $slide 'Timing' 44 293 331 32 23 $orange $true 'subheading'
                        Add-Text $slide (([string]$s.bullets[1]) -replace '^Timing: ','') 44 335 331 80 22 $ink
                        Add-Image $slide $image 399 158 519 280
                        Caption $slide 'Separate binary shutdown task: 126 labels (95 positive / 31 negative), earlier eleven-feature signal set. ROC AUC is not six-cause accuracy.' 465
                    }
                    'selective' {
                        Add-Text $slide ([string]$s.method_line) 44 126 870 35 18 $blue $true 'method_subtitle'
                        $p=$s.selective
                        Add-Text $slide ([string]$p.precision) 44 172 414 55 39 $ink $true 'precision'
                        Add-Text $slide 'Observed precision' 44 234 414 30 19 $ink
                        Add-Text $slide ([string]$p.hits+' of '+$p.confirmed+' confirmed flags were cable cuts') 44 266 414 27 17 $gray
                        Add-Text $slide ([string]$p.recall) 504 172 413 55 39 $ink $true 'recall'
                        Add-Text $slide 'Recall of confirmed cable cuts' 504 234 413 30 19 $ink
                        Add-Text $slide ([string]$p.hits+' of '+$p.positives+' found; '+$p.missed+' missed') 504 266 413 27 17 $gray
                        Add-Text $slide ([string]$p.hits+' confirmed cable cuts') 44 310 280 25 16 $blue $true 'legend'
                        Add-Text $slide ([string]$p.other+' other confirmed cause') 337 310 280 25 16 $orange $true 'legend'
                        Add-Text $slide ([string]$p.unknown+' unknown causes') 643 310 274 25 16 $gray $true 'legend'
                        $unit=874/[double]$p.flagged;$barX=44
                        foreach($v in @(@{n=[int]$p.hits;c=$blue},@{n=[int]$p.other;c=$orange},@{n=[int]$p.unknown;c=(Color '#B8BBC0')})) {
                            Add-DataBar $slide $barX 345 ($unit*$v.n) 45 $v.c $v.n;$barX+=$unit*$v.n
                        }
                        Add-Text $slide ([string]$p.unknown+' unknown causes remain unvalidated') 333 354 550 29 20 $ink $true 'unknown_majority'
                        Add-Text $slide ([string]$p.flagged+' flagged observations') 44 399 870 27 17 $gray
                        Add-Text $slide 'Training branch: at least 3 confirmed target cases and at least 70% purity among confirmed labels.' 44 435 870 25 15 $gray $false 'vote_rule'
                        Add-Text $slide 'Then require at least two algorithm votes. Otherwise, abstain.' 44 464 870 25 15 $gray $false 'agreement_rule'
                        Add-Text $slide 'These are investigation candidates. Precision on unknown cases is unverified.' 44 491 870 25 16 $ink $true 'qualification'
                    }
                    'conclusion' {
                        Add-Bullets $slide $s.bullets 44 151 870 258 24
                        Add-Text $slide 'Next study' 44 431 870 29 20 $blue $true 'subheading'
                        Add-Text $slide ([string]$s.next_study) 44 468 870 44 19 $ink $false 'future_question'
                    }
                    'limitations' {
                        Add-Bullets $slide $s.bullets 44 124 870 111 18 4
                        Add-Image $slide $image 42 237 875 220
                        Caption $slide ([string]$s.caption) 468
                    }
                    'table' {
                        Add-Text $slide ([string]$s.bullets[0]) 44 125 870 40 20
                        Add-Table $slide $s.tables[0] 44 176 874 285 16
                        Caption $slide ([string]$s.caption) 475
                    }
                    'selective_thresholds' {
                        Add-Text $slide 'Signal features > three assignments > training-qualified votes > threshold > suggestion / abstention' 44 133 870 70 20
                        Add-Table $slide $s.tables[0] 44 224 874 190 17
                        Caption $slide 'Coverage denominator: 283. Three-vote precision is undefined because none of its 25 flags has a confirmed cause.' 465
                    }
                    default {
                        if($s.number -like 'B*') {
                            Add-Image $slide $image 42 133 875 323
                        } else {
                            $lead=$(if($s.number -eq '4'){1}elseif($s.number -eq '14'){2}else{1})
                            Add-Bullets $slide $s.bullets 44 124 870 72 19 $lead
                            Add-Image $slide $image 42 190 875 266
                        }
                        Caption $slide ([string]$s.caption) 468
                    }
                }
                Add-Text $slide 'Kolby & Eastwood · VIP Fall 2026' 43 517 810 15 10 $gray $false 'footer'
                Add-Text $slide ($(if($s.number -like 'B*'){[string]$s.index+' ('+$s.number+')'}else{[string]$s.index})) 862 517 60 15 10 $gray $false 'page'
            }
            $slide.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text=[string]$s.notes_full
        }
        $presentation.SaveAs([string]$config.output,24)
        $presentation.Close();$presentation=$null
        Write-Output ('Saved editable PowerPoint: '+$config.output)
    }
    # Render the saved canonical file, not an approximate reconstruction.
    $presentation=$app.Presentations.Open([string]$config.output,-1,0,0)
    New-Item -ItemType Directory -Path ([string]$config.renders) -Force | Out-Null
    $presentation.Export([string]$config.renders,'PNG',1600,900)
    $presentation.SaveAs([string]$config.pdf,32)
    if(-not $RenderOnly) {
        $script:records | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path ([string]$config.revision) 'native_layout_checks.json') -Encoding UTF8
    }
    Write-Output ('Rendered '+$presentation.Slides.Count+' actual slides and exported PDF review copy.')
    $issues=@($script:records | Where-Object {$_.overflow})
    Write-Output ('Native text-fit warnings: '+$issues.Count)
    foreach($issue in $issues){Write-Output ('LAYOUT '+$issue.slide+' '+$issue.name+' '+$issue.text_height+' > '+$issue.height)}
} catch {
    Write-Output $_.InvocationInfo.PositionMessage
    Write-Output $_.ScriptStackTrace
    throw
} finally {
    if($presentation){$presentation.Saved=-1;$presentation.Close()}
    if(($initialPresentations -eq 0) -and ($app.Presentations.Count -eq 0)){$app.Quit()}
}
