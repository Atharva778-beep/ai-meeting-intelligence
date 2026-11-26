
Add-Type -AssemblyName System.Speech

$script = @"
Project meeting: Website Launch Planning.

Rahul: Good morning, everyone. Today we need to finalize our website launch plan. We are targeting December eighth for the launch.

Priya: I will take responsibility for testing the login and registration features. I will complete the testing by December third and share the results with everyone.

Amit: I will prepare the project documentation, including the user guide and technical notes. I will finish it by December fifth.

Rahul: Great. I will complete the homepage design by December second. After that, Priya can test the complete website.

Priya: One concern is that if we find bugs during testing, we may need extra time to fix them.

Amit: I agree. We should have a final review before launch.

Rahul: Let's make this our decision. We will launch the website on December eighth, provided that testing is complete and all critical bugs are fixed.

Priya: Agreed. I own login and registration testing, due December third.

Amit: Agreed. I own the project documentation, due December fifth.

Rahul: And I own the homepage design, due December second. Thank you, everyone. That concludes today's meeting.
"@

$speech = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speech.Rate = -1
$speech.Volume = 100

$output = Join-Path $PSScriptRoot "website-launch-planning.wav"
$speech.SetOutputToWaveFile($output)
$speech.Speak($script)
$speech.Dispose()

Write-Host "Recording created successfully:"
Write-Host $output
