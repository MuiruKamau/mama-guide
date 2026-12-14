// The pink and blue baby shoes hanging on each side of the welcome screen. Decoration only.
function Shoe({ place, colour }: { place: "a" | "b"; colour: "pink" | "blue" }) {
  return (
    <div className={`shoe ${place} ${colour}`}>
      <i />
      <svg viewBox="0 0 120 100">
        <path d="M28 20h38l3 26c2 8 14 9 25 13 14 5 17 17 13 26H25c-7-3-6-13-3-22 4-13 6-27 6-43z" fill="var(--body)" />
        <path d="M88 57c15 4 23 14 19 28H82c-5-10-2-21 6-28z" fill="var(--cuff)" />
        <rect x="17" y="82" width="94" height="12" rx="6" fill="#fff" stroke="var(--trim)" strokeWidth="2" />
        <rect x="23" y="11" width="48" height="16" rx="8" fill="var(--cuff)" stroke="var(--body)" strokeWidth="2" />
        <path d="M46 72c-8-6-11-9-11-13a5.500 5.500 0 0 1 11-2 5.500 5.500 0 0 1 11 2c0 4-3 7-11 13z" fill="#fff" />
        <path
          d="M70 47c-11-11-18-6-15 0s10 4 15 0zm0 0c4-14 14-13 14-6s-8 8-14 6zm0 0-5 13m5-13 8 10"
          fill="var(--cuff)" stroke="var(--trim)" strokeWidth="2.500" strokeLinecap="round" strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

export function Shoes() {
  return (
    <>
      <div className="shoes left" aria-hidden="true">
        <Shoe place="a" colour="pink" />
        <Shoe place="b" colour="blue" />
      </div>
      <div className="shoes right" aria-hidden="true">
        <Shoe place="a" colour="blue" />
        <Shoe place="b" colour="pink" />
      </div>
    </>
  );
}
