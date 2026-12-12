import React from "react";
import {render,screen,cleanup} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {ReferralNetwork} from "./referral-network";
import {LangProvider} from "./i18n";
afterEach(() => { cleanup(); localStorage.removeItem("rw_lang"); });
it("shows anonymous network and explicit truncation",()=>{
 render(<ReferralNetwork data={{nodes:[{id:"root",parent:null,level:0},{id:"child",parent:"root",level:1}],level_counts:[{level:1,count:1}],truncated:true}}/>);
 expect(screen.getByRole("img",{name:"Обезличенный граф реферальной сети"})).to.be.ok;
 expect(screen.getByText("Участник 1")).to.be.ok;
 expect(screen.getByText(/сеть продолжается/)).to.be.ok;
});
it("shows root without inventing invitees",()=>{
 render(<ReferralNetwork data={{nodes:[{id:"root",parent:null,level:0}],level_counts:[{level:1,count:0}],truncated:false}}/>);
 expect(screen.getByText("Вы")).to.be.ok;
 expect(screen.queryByText(/^Участник \d+$/)).to.be.null;
 expect(screen.queryByText(/сеть продолжается/)).to.be.null;
});

for (const [locale, heading, graph, member, level, summary, limit] of [
  ["en", "Your referral network", "Anonymous referral network graph", "Member 1", "Level 1", "Members are anonymous. Invitations shown:", "The display limit has been reached"],
  ["uk", "Ваша реферальна мережа", "Знеособлений граф реферальної мережі", "Учасник 1", "Рівень 1", "Учасників знеособлено. Кількість показаних запрошень:", "Досягнуто межі відображення"],
]) {
  it("labels the referral graph and its limits in " + locale, () => {
    localStorage.setItem("rw_lang", locale);
    const data = {nodes: [{id: "root", parent: null, level: 0}, {id: "child", parent: "root", level: 1}],
      level_counts: [{level: 1, count: 1}], truncated: true};
    const view = render(<LangProvider><ReferralNetwork data={data}/></LangProvider>);
    expect(screen.getByRole("heading", {name: heading})).to.be.ok;
    expect(screen.getByRole("img", {name: graph})).to.be.ok;
    expect(screen.getByText(member)).to.be.ok;
    expect(screen.getByText(level)).to.be.ok;
    expect(screen.getByText(summary + " 1")).to.be.ok;
    expect(screen.getByText(new RegExp(limit))).to.be.ok;
    view.rerender(<LangProvider><ReferralNetwork data={{nodes: [], level_counts: [], truncated: false}}/></LangProvider>);
    expect(screen.getByText(summary + " 0")).to.be.ok;
    expect(screen.queryByText(new RegExp(limit))).to.be.null;
  });
}

it("puts the labelled scrollable chart in the keyboard tab order", async () => {
  const user = userEvent.setup();
  const data = {nodes: [{id: "root", parent: null, level: 0}], level_counts: [], truncated: false};
  render(<><button type="button">Before chart</button><ReferralNetwork data={data}/><button type="button">After chart</button></>);
  await user.tab();
  expect(document.activeElement).to.equal(screen.getByRole("button", {name: "Before chart"}));
  await user.tab();
  const region = screen.getByRole("region", {name: "Ваша реферальная сеть"});
  expect(document.activeElement).to.equal(region);
  expect(region.contains(screen.getByRole("img", {name: "Обезличенный граф реферальной сети"}))).to.equal(true);
  await user.tab();
  expect(document.activeElement).to.equal(screen.getByRole("button", {name: "After chart"}));
});
