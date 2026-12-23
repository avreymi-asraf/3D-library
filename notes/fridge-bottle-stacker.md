# Fridge stacker for lying beer bottles (2026-12-23)

Wanted: three lying bottles, a plastic piece on top, three more, and so on. Any bottle size, cans too, nice looking.
Searched Printables, MakerWorld, Thangs and GitHub with eight wordings. Pages and pictures read; no file was downloaded or measured.

| Model | Fits the idea | Problem | License |
| --- | --- | --- | --- |
| [Stackable beer and bottle organizer](https://www.printables.com/model/240881-stackable-beer-and-bottle-organizer), Petr Bojar | Yes, 3 on 3 | Round cradles, no size range given. Few prints reported | CC BY-NC-SA |
| [Stackable holder for 70 mm bottles](https://makerworld.com/en/models/3401020), Rob Engineering | Yes, 3 on 3 | Made for 70 mm only | Standard Digital File |
| [StackSmart](https://makerworld.com/en/models/2445734), OzirWorks | 48 to 80 mm | Bottom piece only: pyramid | Standard Digital File |
| [Bottle/can holder](https://makerworld.com/en/models/19431), schiko | Most printed (5,674) | Bottom piece only: pyramid. One file per size | BY-NC-SA |

Printables refused the automatic download with a bot check, so download by hand.
## Second round, same day: 45 model pages, comments read

Best ready-made for 330 ml: [Fridge Bottle Holder](https://makerworld.com/en/models/1539240-fridge-bottle-holder), Adivor. 3 on 3, one-piece parts,
up to 65 mm, 95 g for both parts, 5.0 from 12 ratings. Standard Digital File License. Needs a Bambu account to download.
Rob Engineering's rows are shifted by half a bottle, so not a true 3 on 3.
Comments: wrong size is the top complaint, wave or V shapes fix it, joining pins break, some racks slide on glass.
Comments can be read at `api.bambulab.com/v1/comment-service/commentandrating?designId=ID&offset=0&limit=20`
and in the Printables API with `comments(targetObjectId: ID, targetType: print) { text }`.
Not reachable: Thingiverse, Reddit, Amazon, BeerAdvocate, Cults3D. Snapmaker Space answers curl (HTML): five searches, no lying-bottle rack on the first page.
Full comparison (Hebrew, private): https://claude.ai/artifact/UkatiGSmvG7jDWPw3kTNeA

Result: own design in 3D-factory, `models/bottle-stacker/`.
Sizes: 330 ml longneck 60.4 to 61.3 mm (O-I and Berlin Packaging catalogues), 500 ml 68.5 (O-I) to 70, can 66, slim can 53 to 58. Israeli brands not found.

## Chosen, same day: schiko's universal model

[Universal Fridge Stacking Aid](https://www.printables.com/model/1231854-universal-fridge-stacking-aid), CC BY-SA. The owner picked it and downloaded the file.
Measured: 319 x 13.3 x 100 mm, wall 2.4, ten ridges 32 mm apart. Good for bottles up to about 63 mm (every second groove, 64 mm).
66 mm cans and 70 mm bottles must take every third groove (96 mm): too far apart for a steady pile.
Remix with 36 mm grooves: 3D-factory, `models/bottle-base-wave/`. Not printed yet.
