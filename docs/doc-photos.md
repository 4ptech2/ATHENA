# Local photo review (DS-8)

Use only on the authorized PC in a private local folder outside cloud sync. Keep output outside Git or in a directory Git explicitly ignores. Setup refuses visible or tracked output. The review contains personal images. Keep the outputs, the choices file and the candidate list out of share packages. No photo goes to a server. The command requires the pinned PDFium package. It has no Pillow or OCR dependency.

## Review a complete filing snapshot

1. Provide an absolute workers folder containing documents.json and the already filed documents. Use a separate, new review folder. Example with invented paths on the authorized PC

   `python reader/doc_photos.py plan "D:\Private\Filed" --out "D:\Private\Review-01"`

2. Check the counts. **offered** counts workers with any candidates. **full_pages** counts images covering at least 80% of a page by bounding area. **errors** counts skipped unreadable inputs or images. Check the inputs before continuing if errors occurred. A candidate can be a scan, logo or signature. Pictures shared across workers are labelled with a count. They remain available for review. Coverage alone says nothing about correct photo recognition.
3. Open review.html locally. Match each internal worker key to the correct person. Click one picture or **None** for each displayed worker. Never choose a whole ID or document as a portrait. There is no automatic selection, face detection or cropping. Use **Save choices on this PC** and keep choices.json in a private local folder. It contains the review fingerprint and choices, with no pictures. Avoid shared browser download locations.
4. Apply that file to the same review, using a new output folder

   `python reader/doc_photos.py apply "D:\Private\Review-01" "D:\Private\choices.json" --out "D:\Private\Photos-01"`

5. The chosen folder contains only selected images grouped by worker. Keep the whole output together. A different decision needs a fresh output folder. Do not use an incomplete output. Old runs stay unchanged.

## Interface with document filing and DS-6

The DS-4 workers map uses keys like r-1000001 or BFID-01-90002. Each record has folders, left and files. Each eligible path must start with one of that worker’s folders and use the matching kind directory. Two workers cannot claim the same folder. The module ignores original source paths. It reads PDFs from 1 CV and 2 ID for CV, Aadhaar, PAN, Passport, Driving licence and Voter / ration card, plus filed Photo PDFs and standalone JPG, JPEG and PNG files from 5 Other. PDF images become PNG. Standalone photos keep their original bytes and may include metadata. Images over 16 million pixels or files over 64 MiB are skipped. Candidate references use 1-based page and image numbers within the filed PDF.

DS-6 should be pointed explicitly at one complete approved output, never the review directory. This is a full snapshot. Do not switch to a partial worker set. Verify SHA256SUMS against photos.json and verify each chosen file's SHA-256. The version 1 workers map is keyed by internal worker key. Each entry has photo (relative chosen path), sha256, mime, width, height, chosenAt (UTC), and from (filed path, page, image). For a missing or invalid entry preserve the existing profile behaviour. No choice is written back to BlueForce here.

Before production use, Claude should verify the filing interface and measure coverage on approved data after DS-5. Record workers reviewed, offered, chosen, none, full pages, duplicates and errors as counts only. Have a person check correct matches separately. No real-world accuracy claim follows from synthetic fixtures.
