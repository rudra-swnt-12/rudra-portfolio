import Image from "next/image";
import { Sparkle } from "./Sparkle";

export function Portrait({ src, alt }: { src: string; alt: string }) {
  return (
    <figure className="portrait">
      <div className="portrait-frame">
        <Image src={src} alt={alt} fill priority sizes="(min-width: 960px) 26rem, 90vw" />
      </div>
      <span className="portrait-orb" aria-hidden="true" />
      <Sparkle className="portrait-spark" />
    </figure>
  );
}
