import { useEffect, useRef, useState } from 'react';
import { accountAt, belongsTo } from '../accounts/schedule';
import { goToAccount } from '../accounts/go';
import { cameraShared } from '../cameras/shared';
import { accountById, ACCOUNTS, personOf, saidAt, type Account } from '../data/accounts';
import { nowOnScreen, useNowOnScreen } from '../map/time';
import { at, formatLate } from '../simulation/clock';
import { DURATION } from '../simulation/constants';
import type { LinkView } from '../state/link';
import { useClock, usePrefs, useView } from '../state/store';
import { Tag } from './bits';
import { CloseIcon, ListIcon } from './icons';

/** What is on screen, by the name a link would use. */
const useViewOnScreen = (): LinkView => useView((s) => (s.over === 'map' ? 'map' : s.cutaway ? 'hull' : s.camera));

/** As a quotation is printed: marks inside marks, and dots where it was cut. */
function printed(words: string): string {
  const s = words.replaceAll('“', '‘').replaceAll('”', '’').replaceAll(' - ', ' – ');
  return `“${/^[a-z]/.test(s) ? '…' : ''}${s}${/[.?!]’?$/.test(s) ? '' : ' …'}”`;
}

/** The account that belongs to this moment and view, or the one being read in the panel. */
function useCurrent(): { card: Account | null; pin: Account | null } {
  const view = useViewOnScreen();
  const t = useNowOnScreen(1);
  const speed = useClock((s) => s.speed);
  const on = usePrefs((s) => s.accounts);
  const sheet = useView((s) => s.sheet);
  const photo = useView((s) => s.over === 'photo');
  if (photo) return { card: null, pin: null };
  const open = sheet?.kind === 'account' ? accountById(sheet.id) : undefined;
  // The mark stands for a while around its moment, not for the whole night.
  if (open) return { card: null, pin: belongsTo(open, view) && Math.abs(t - open.t) < 240 ? open : null };
  const card = on ? accountAt(t, view, speed) : null;
  return { card, pin: card };
}

/** A few words over the scene, as the clock reaches the moment they are about. */
export function AccountCard() {
  const { card } = useCurrent();
  const [hidden, hide] = useState<string | null>(null);
  if (!card || hidden === card.id) return null;
  const who = personOf(card);
  return (
    <section className="said" key={card.id} aria-label={`${who.name}, in their own words`}>
      <button className="said__open" title="Read the whole account" onClick={() => useView.getState().openSheet({ kind: 'account', id: card.id })}>
        {card.asked && <span className="said__asked">{card.asked}</span>}
        <span className="said__line">{printed(card.line)}</span>
        <span className="said__who"><strong>{who.name}</strong> <span>{who.role}. {card.place}.</span></span>
      </button>
      <button className="ib ib--small" aria-label="Hide this account" title="Hide this one. Settings turns them all off." onClick={() => hide(card.id)}><CloseIcon /></button>
    </section>
  );
}

/** Marks the place on the ship. The scene moves it; React only says whose it is. */
export function AccountPin() {
  const { pin } = useCurrent();
  const ref = useRef<HTMLDivElement>(null);
  const spot = pin?.spot ? pin : null;
  useEffect(() => {
    cameraShared.pin = spot ? ref.current : null;
    return () => {
      cameraShared.pin = null;
    };
  }, [spot]);
  if (!spot) return null;
  return (
    <div className="pins">
      <div className="pin" ref={ref} data-id={spot.id} key={spot.id} style={{ visibility: 'hidden' }}>
        <button onClick={() => useView.getState().openSheet({ kind: 'account', id: spot.id })}>
          <i /><span>{personOf(spot).name}</span>
        </button>
      </div>
    </div>
  );
}

/** One account in full. */
export function AccountPanel({ id }: { id: string }) {
  const view = useViewOnScreen();
  const t = useNowOnScreen(5);
  const a = accountById(id);
  if (!a) return <p>This account is not here any more.</p>;
  const who = personOf(a);
  const said = saidAt(a);
  const i = ACCOUNTS.indexOf(a);
  const [back, next] = [ACCOUNTS[i - 1], ACCOUNTS[i + 1]];
  const others = ACCOUNTS.filter((x) => x.who === a.who && x !== a);
  const there = Math.abs(t - a.t) < 60 && view === a.view;
  return (
    <article>
      <p className="when">{a.when} {a.evidence === 'documented' ? null : <Tag e="estimated" />}</p>
      <figure className="quote">
        <blockquote cite={said.url}>
          {a.asked && <p className="quote__asked">{a.asked}</p>}
          {a.words.map((w) => <p key={w}>{printed(w)}</p>)}
        </blockquote>
        <figcaption><strong>{who.name}</strong><span>{who.role}</span><span>{a.place}</span></figcaption>
      </figure>
      {!there && <button className="tb tb--line quote__go" onClick={() => goToAccount(a)}>Go to this moment</button>}
      <p>{a.context}</p>
      {a.caveat && <p className="caveat">{a.caveat}</p>}
      {others.length > 0 && (
        <>
          <h4>Also from {who.name}</h4>
          <AccountRows list={others} />
        </>
      )}
      <h4>Source</h4>
      <ul className="srcs">
        <li>
          <a href={said.url} target="_blank" rel="noreferrer">{said.title}</a>
          <span>{said.where}</span>
          <p>Transcript by the Titanic Inquiry Project.</p>
        </li>
      </ul>
      <button className="tb quote__all" onClick={() => useView.getState().openSheet({ kind: 'accounts' })}><ListIcon />All accounts</button>
      <nav className="steps" aria-label="Other accounts, in order of time">
        {back && <button className="tb tb--line" onClick={() => open(back)}>Back</button>}
        {next && <button className="tb tb--line" onClick={() => open(next)}>Next: {personOf(next).name}</button>}
      </nav>
    </article>
  );
}

/** Opens an account and goes to where and when it belongs. */
export function open(a: Account): void {
  goToAccount(a);
  useView.getState().openSheet({ kind: 'account', id: a.id });
}

function AccountRows({ list, now }: { list: Account[]; now?: string }) {
  return (
    <ul className="accts">
      {list.map((a) => (
        <li key={a.id} aria-current={now === a.id ? 'true' : undefined}>
          <button onClick={() => open(a)}>
            <span className="accts__t">{formatLate(a.t)}</span>
            <span className="accts__b">
              <strong>{personOf(a).name}</strong> <small>{personOf(a).role}</small>
              <span>{a.asked ? `${a.asked} ` : ''}{printed(a.line)}</span>
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}

const CHAPTERS: [from: number, title: string][] = [
  [0, 'The collision'],
  [at(23, 45), 'Below decks'],
  [at(0, 35), 'The boats'],
  [at(2, 2), 'The last minutes'],
  [DURATION + 1, 'After she had gone'],
];

/** Everyone, in the order of the night. */
export function AccountList() {
  const t = useNowOnScreen(5);
  const now = ACCOUNTS.findLast((a) => a.t <= t && t - a.t < 120)?.id;
  const ref = useRef<HTMLDivElement>(null);
  // Opens at the hour the visitor is in.
  useEffect(() => {
    const at = nowOnScreen();
    const i = ACCOUNTS.findIndex((a) => a.t >= at);
    if (at > 300 && i > 0) ref.current?.querySelectorAll('.accts li')[i]?.scrollIntoView({ block: 'center' });
    else ref.current?.closest('.sheet__body')?.scrollTo(0, 0);
  }, []);
  return (
    <div ref={ref}>
      <p>Evidence given in 1912 to the United States Senate and to the British inquiry, nearly all of it spoken under oath. Choose one to go to its time and place.</p>
      {CHAPTERS.map(([from, title], i) => {
        const list = ACCOUNTS.filter((a) => a.t >= from && a.t < (CHAPTERS[i + 1]?.[0] ?? Infinity));
        return (
          <section key={title}>
            <h3>{title}</h3>
            <AccountRows list={list} now={now} />
          </section>
        );
      })}
    </div>
  );
}

/** The accounts that go with something else on screen: an event, a room, a compartment, a ship. */
export function AccountLinks({ of, title = 'In their own words' }: { of(a: Account): boolean; title?: string }) {
  const list = ACCOUNTS.filter(of);
  if (!list.length) return null;
  return (
    <>
      <h4>{title}</h4>
      <AccountRows list={list} />
    </>
  );
}

export function toggleAccounts(): void {
  const { sheet, openSheet } = useView.getState();
  openSheet(sheet?.kind === 'accounts' ? null : { kind: 'accounts' });
}
