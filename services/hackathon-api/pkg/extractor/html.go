package extractor

import (
	"io"
	"strings"

	"github.com/PuerkitoBio/goquery"
	"hackathon-api/pkg/entity"
)

// HTMLDetails retains paragraph/list boundaries and associates text blocks with
// the most recent heading. Summary contains meaningful prose before the first
// section heading. The parser never executes source markup.
type HTMLDetails struct {
	Text     string                      `json:"text"`
	Summary  string                      `json:"summary"`
	Sections []entity.DescriptionSection `json:"sections"`
}

func ExtractHTMLDetails(r io.Reader) (HTMLDetails, error) {
	doc, err := goquery.NewDocumentFromReader(r)
	if err != nil {
		return HTMLDetails{}, err
	}
	doc.Find("script, style, noscript, nav, footer, header, iframe, svg, form, button").Remove()
	root := doc.Find("body")
	if root.Length() == 0 {
		root = doc.Selection
	}

	var all []string
	var summary []string
	sections := make([]entity.DescriptionSection, 0)
	current := -1
	addText := func(text string) {
		text = cleanText(text)
		if text == "" {
			return
		}
		all = appendUnique(all, text)
		if current < 0 {
			summary = appendUnique(summary, text)
		} else {
			sections[current].Content = appendUnique(sections[current].Content, text)
		}
	}

	root.Find("h1, h2, h3, h4, h5, h6, p, li, dt, dd").Each(func(_ int, node *goquery.Selection) {
		tag := strings.ToLower(goquery.NodeName(node))
		text := cleanText(node.Text())
		if text == "" {
			return
		}
		if strings.HasPrefix(tag, "h") && len(tag) == 2 {
			sections = append(sections, entity.DescriptionSection{Heading: text, Content: []string{}})
			current = len(sections) - 1
			return
		}
		// Standalone emphasized labels commonly act as section headings. Requiring
		// a single content node avoids dropping prose before a nested <b>/<strong>.
		if tag == "p" && node.Contents().Length() == 1 && node.Find("strong, b").Length() == 1 {
			sections = append(sections, entity.DescriptionSection{Heading: text, Content: []string{}})
			current = len(sections) - 1
			return
		}
		addText(text)
	})

	if len(all) == 0 {
		plain := cleanText(root.Text())
		if plain != "" {
			all = append(all, plain)
			summary = append(summary, plain)
		}
	}
	return HTMLDetails{Text: strings.Join(all, "\n\n"), Summary: strings.Join(summary, "\n\n"), Sections: sections}, nil
}

func cleanText(s string) string {
	lines := strings.Fields(strings.ReplaceAll(strings.ReplaceAll(s, "\u00a0", " "), "\r", " "))
	return strings.TrimSpace(strings.Join(lines, " "))
}

func appendUnique(values []string, value string) []string {
	if len(values) == 0 || values[len(values)-1] != value {
		return append(values, value)
	}
	return values
}
