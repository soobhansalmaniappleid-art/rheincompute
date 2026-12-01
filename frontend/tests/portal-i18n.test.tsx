import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { Tr, useT } from "@/components/tr";
import { LanguageProvider } from "@/lib/i18n";

function Sample() {
  const tr = useT();
  return (
    <>
      <p>
        <Tr>API requests</Tr>
      </p>
      <p>{tr("Create a customer organization for {company}?", { company: "Acme GmbH" })}</p>
      <p>{tr("An untranslated sentence")}</p>
    </>
  );
}

describe("portal translations", () => {
  afterEach(() => window.localStorage.clear());

  it("renders English source text by default", () => {
    render(
      <LanguageProvider>
        <Sample />
      </LanguageProvider>,
    );
    expect(screen.getByText("API requests")).toBeInTheDocument();
    expect(screen.getByText("Create a customer organization for Acme GmbH?")).toBeInTheDocument();
  });

  it("renders German with placeholders filled after translation", async () => {
    window.localStorage.setItem("rhein_language", "de");
    render(
      <LanguageProvider>
        <Sample />
      </LanguageProvider>,
    );
    expect(await screen.findByText("API-Anfragen")).toBeInTheDocument();
    expect(screen.getByText("Kundenorganisation für Acme GmbH anlegen?")).toBeInTheDocument();
    expect(screen.getByText("An untranslated sentence")).toBeInTheDocument();
  });
});
