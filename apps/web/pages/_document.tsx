import Document, { Html, Head, Main, NextScript } from 'next/document';

export default class MyDocument extends Document {
 render() {
 return (
 <html lang="tr">
 <Head />
 <body className="bg-gray-50">
 <Main />
 <NextScript />
 </body>
 </html>
 );
 }
}