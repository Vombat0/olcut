type NextApiRequest = {
  method: string;
  query: Record<string, string>;
};

type NextApiResponse = {
  status: (code: number) => {
    json: (data: Record<string, unknown>) => void;
  };
};

export default function handler(req: NextApiRequest, res: NextApiResponse) {
  res.status(200).json({ status: 'ok', service: 'web' });
}