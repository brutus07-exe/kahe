package extractor

import (
	"strings"
	"testing"
)

func TestExtractHTMLDetailsPreservesSummaryAndSections(t *testing.T) {
	input := `<div><p>Welcome to the hackathon.</p><p><strong>Eligibility</strong></p><ul><li>College students</li><li>Working professionals</li></ul><h2>Format</h2><p>Two rounds.</p></div>`
	got, err := ExtractHTMLDetails(strings.NewReader(input))
	if err != nil {
		t.Fatalf("ExtractHTMLDetails() error = %v", err)
	}
	if got.Summary != "Welcome to the hackathon." {
		t.Fatalf("summary = %q", got.Summary)
	}
	if len(got.Sections) != 2 {
		t.Fatalf("sections = %#v", got.Sections)
	}
	if got.Sections[0].Heading != "Eligibility" || len(got.Sections[0].Content) != 2 {
		t.Fatalf("eligibility section = %#v", got.Sections[0])
	}
	if got.Sections[1].Heading != "Format" || got.Sections[1].Content[0] != "Two rounds." {
		t.Fatalf("format section = %#v", got.Sections[1])
	}
}

func TestExtractHTMLDetailsRemovesScriptsAndKeepsMalformedText(t *testing.T) {
	input := `<main><p>Useful <b>description</b></p><script>secret()</script><ul><li>First item<li>Second item</ul>`
	got, err := ExtractHTMLDetails(strings.NewReader(input))
	if err != nil {
		t.Fatalf("ExtractHTMLDetails() error = %v", err)
	}
	if strings.Contains(got.Text, "secret()") {
		t.Fatalf("script content leaked into text: %q", got.Text)
	}
	if !strings.Contains(got.Text, "Useful description") || !strings.Contains(got.Text, "Second item") {
		t.Fatalf("meaningful text lost: %q", got.Text)
	}
}
