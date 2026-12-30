# Website and CV of Martino Borsato

Everything is generated from **`cv.yaml`**: the website in English and Italian, and four PDFs
(full and two-page CV, in both languages).

## Making a change

1. Open `cv.yaml` on github.com and click the pencil.
2. Add a line. For example, a talk (those on behalf of LHCb appear by themselves):

   ```yaml
   talks:
     - {when: 2027-03, event: MITP workshop, place: "Mainz, Germany", title: "My title", url: "https://..."}
   ```

   or a paper (title, journal and DOI are filled in from INSPIRE):

   ```yaml
   papers:
     - arxiv: "2701.01234"
       topic: rare        # rare, dark, ml or detectors
       selected: true     # also on the home page and in the two-page CV
   ```

   or a student (Students page and full CV; the totals are counted by themselves):

   ```yaml
   students:
     bachelor:
       - {name: Name Surname, where: Milano-Bicocca, year: now}     # now = in progress, then the year
   ```

3. Click *Commit changes*. The site and the PDFs are rebuilt within a few minutes.

If something is mistyped the build fails, GitHub sends you an email, and the old site stays online.

## What happens without you

Every Monday the site is rebuilt.

- **Talks for LHCb.** New records on the CERN Document Server are checked, and every LHCb talk with your
  name as author is added to the website and the CVs. They are kept in `cache/cds_talks.json`. To correct
  one, write it in `cv.yaml` with the same `cds:` number: your version wins.
- **Papers.** Journal references, DOIs, the number of papers and the h-index come from INSPIRE. If INSPIRE
  has a new paper of yours with at most 100 authors that is not in `cv.yaml`, a GitHub issue shows you the
  lines to paste. LHCb papers cannot be recognised automatically, because everybody signs them, so add
  those you worked on yourself.

If INSPIRE or CDS is down, the site is built with the saved data and the check continues the week after.

## First-time setup

1. Create a **public** repository named `MartinoBorsato.github.io` and upload the contents of this
   folder, including the hidden `.github` folder. From a terminal:

   ```sh
   git init -b main && git add . && git commit -m "First version"
   git remote add origin git@github.com:MartinoBorsato/MartinoBorsato.github.io.git
   git push -u origin main
   ```

2. In the repository, *Settings → Pages → Build and deployment → Source*: choose **GitHub Actions**.
   If the first build ran before this step, start it again from the *Actions* tab.
3. The site is now at `https://martinoborsato.github.io`.

### Your own domain

1. In your GitHub **account** settings, *Pages → Add a domain*, verify `martinoborsato.com`
   (you add one TXT record at your registrar).
2. In the repository, *Settings → Pages → Custom domain*, enter `martinoborsato.com`.
3. At your registrar, delete the default records and add:

   | Type  | Name | Value |
   |-------|------|-------|
   | A     | @    | 185.199.108.153 |
   | A     | @    | 185.199.109.153 |
   | A     | @    | 185.199.110.153 |
   | A     | @    | 185.199.111.153 |
   | CNAME | www  | MartinoBorsato.github.io |

4. Within a day, tick *Enforce HTTPS* on the same page.

## Links that never change

- https://martinoborsato.com/cv/Borsato_CV.pdf
- https://martinoborsato.com/cv/Borsato_CV_short.pdf
- https://martinoborsato.com/cv/Borsato_CV_it.pdf
- https://martinoborsato.com/cv/Borsato_CV_breve_it.pdf

Use these on the university page, the group page and anywhere else that asks for a CV.

## Building on your computer (optional)

```sh
pip install -r requirements.txt
python build.py            # everything, in dist/ (needs a LaTeX installation with xelatex)
python build.py --no-pdf   # website only
```

Italian applications often ask for date and place of birth. These are left out of the public site on purpose.
To get PDFs that include them, create a file `private.yaml` next to `cv.yaml` and build locally.
Git ignores that file, so it is never published:

```yaml
lines: {en: "Born in ... on ...", it: "Nato a ... il ..."}
```

## Files

- `cv.yaml` content
- `templates/` page and CV layouts, and `ui.yaml` with titles and labels in both languages
- `static/` style sheet, photo, pictures and fonts (STIX Two and Hanken Grotesk, SIL Open Font License)
- `static/detector.js`, `static/lhcb.bin` the 3D detector on the home page
- `cache/` last data from INSPIRE and CDS, updated automatically
- `build.py` the script that puts it all together
- `tools/detector/` how the 3D model and the illustrations were made (not needed to build the site)

## Credits

The 3D model is derived from the LHCb detector geometry and a simulated event by the LHCb Collaboration,
distributed with the [Phoenix event display](https://github.com/HSF/phoenix) under the Apache License 2.0
(copy in `tools/detector/LICENSE-Phoenix`). It was cut open along the beam, simplified and coloured.
