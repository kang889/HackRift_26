import type { ButtonHTMLAttributes } from "react";

export const buttonStyle =
  "min-h-12 max-w-full rounded-xl border border-slate-300 px-5 py-3 text-left font-semibold whitespace-normal break-words hover:bg-teal-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700 disabled:cursor-not-allowed disabled:opacity-50";
export default function Button({
  className = "",
  type = "button",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button type={type} className={buttonStyle + " " + className} {...props} />
  );
}
