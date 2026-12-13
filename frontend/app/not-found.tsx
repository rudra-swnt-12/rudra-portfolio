import Link from "next/link";

export default function NotFound() {
  return (
    <section className="shell section notfound">
      <h1>This page isn’t here.</h1>
      <p>The address may be wrong, or the page may have moved.</p>
      <p><Link className="btn btn-lime" href="/#work">See my work</Link></p>
    </section>
  );
}
