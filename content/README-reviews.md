# Reviews: how to add a new one

All client reviews on kantor-communication.com live in one file: `content/reviews.yaml`.
The review cards on the pages are built from that file by `scripts/build_reviews.py`.
Do not edit the review cards in the HTML by hand; they are overwritten on the next build.

## For Dorian

1. Open `content/reviews.yaml`, copy the last block, and fill it in (or paste the review to Claude Code and ask it to add it).
2. Ask Claude Code: "Add the new reviews to the site."

## For Claude Code

When Dorian asks to add one or more reviews:

1. Add a block per review to the end of `content/reviews.yaml` (the order in the file is the order on the page). Fields:
   - `name`: first name and the initial of the surname only ("Nina K."). Never a full surname.
   - `role`, `country`: as the reviewer describes themselves, in English.
   - `page`: `language-institute` unless Dorian says otherwise.
   - `featured`: `false` unless Dorian asks for it to be one of the three always-visible cards (then set another to `false`, so three stay featured).
   - `quote`: the review text without quotation marks, under `quote: >` and indented.
2. Anonymize: wherever the review names or refers to Dorian ("Dorian", "Dr. Kantor", "he" at the start), write `[My language trainer]` (or `[my language trainer]` mid-sentence). Keep the reviewer's own words otherwise.
3. Shorten long reviews only with Dorian's OK; mark every cut with `…`. Fix obvious typos only if Dorian agrees. Remove references to Preply or "the platform".
4. Show Dorian the new block(s) and wait for his OK.
5. Run `python3 scripts/build_reviews.py --check`, then `python3 scripts/build_reviews.py`. The script refuses to write if a field is missing, a name has a full surname, or a quote still names Dorian.
6. Show `git diff --stat` (expect `content/reviews.yaml` and the page that changed), commit with a message like "Reviews: add <names>", and push only when Dorian has approved the push in this conversation. Never `git add -A` or `git add .`; stage the changed files by name.
7. After a minute, check the live page: "Show all reviews (N)" shows the new count and the new review opens under the button.

## Notes

- Ratings on the site read "5-star rated", with no review count next to the stars.
- The Spanish, German and Hungarian pages still carry their own older review texts; they are not built from this file yet.
- The pages contain the markers `<!-- reviews:start -->` and `<!-- reviews:end -->`. Keep them; the script writes only between them.
