import React, {useState} from "react";
import {it} from "node:test";
import {strict as assert} from "node:assert";
import {render, fireEvent} from "@testing-library/react";
import {Connection} from "./connection";

it("moves focus, selection and device instructions together by keyboard and pointer", () => {
  function Devices() {
    const [platform, setPlatform] = useState("ios");
    return <Connection api="" subUrl="" copied={false} onCopy={() => {}}
      platform={platform} platformKeys={["android", "ios", "linux"]} labels={{}}
      onPlatform={setPlatform} guideText={platform + " instructions"} goPlans={() => {}} />;
  }
  const screen = render(<Devices />);
  try {
    const tab = (name: string) => screen.getByRole("tab", {name});
    tab("ios").focus();
    for (const [key, name] of [
      ["ArrowRight", "linux"], ["ArrowRight", "android"], ["ArrowLeft", "linux"],
      ["Home", "android"], ["End", "linux"],
    ]) {
      fireEvent.keyDown(document.activeElement!, {key});
      assert.ok(document.activeElement === tab(name), key + " should focus " + name);
      assert.equal(tab(name).getAttribute("aria-selected"), "true");
      assert.equal(screen.getAllByRole("tab").filter(el => el.tabIndex === 0).length, 1);
      assert.equal(tab(name).tabIndex, 0);
      const panel = screen.getByRole("tabpanel", {name});
      assert.equal(tab(name).getAttribute("aria-controls"), panel.id);
      assert.ok(panel.textContent?.includes(name + " instructions"));
    }
    fireEvent.click(tab("ios"));
    assert.ok(screen.getByRole("tabpanel", {name: "ios"}).textContent?.includes("ios instructions"));
  } finally {
    screen.unmount();
  }
});
