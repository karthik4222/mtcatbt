import {
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from "chart.js";
import { Line } from "react-chartjs-2";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend);

const moodScoreLabel = {
  sad: "Sad",
  anxious: "Anxious",
  stressed: "Stressed",
  angry: "Angry",
  neutral: "Neutral",
  happy: "Happy",
};

export default function Dashboard({ dashboard }) {
  const latestMoodPoint =
    dashboard?.mood_history && dashboard.mood_history.length
      ? dashboard.mood_history[dashboard.mood_history.length - 1]
      : null;
  const labels = (dashboard?.mood_history || []).map((point) =>
    new Date(point.date).toLocaleDateString([], { month: "short", day: "numeric" })
  );
  const points = (dashboard?.mood_history || []).map((point) => Number(point.mood_score || 0));

  const data = {
    labels,
    datasets: [
      {
        label: "Mood Trend",
        data: points,
        borderColor: "#1f6f63",
        backgroundColor: "rgba(31,111,99,0.2)",
        borderWidth: 3,
        tension: 0.35,
        pointRadius: 3,
      },
    ],
  };

  return (
    <section className="glass-card rounded-2xl p-4 shadow-calm">
      <h3 className="font-serif text-xl text-pine">Your Dashboard</h3>
      <div className="mt-3 rounded-xl border border-emerald-900/10 bg-white/80 p-3">
        <div className="grid grid-cols-2 gap-3 text-sm md:grid-cols-3">
          <div>
            <p className="text-slate-500">Check-in Streak</p>
            <p className="text-lg font-semibold text-pine">{dashboard?.checkin_streak || 0} days</p>
          </div>
          <div>
            <p className="text-slate-500">Exercises Completed</p>
            <p className="text-lg font-semibold text-pine">{dashboard?.completion_count || 0}</p>
          </div>
          <div>
            <p className="text-slate-500">Latest Mood</p>
            <p className="text-lg font-semibold text-pine">
              {moodScoreLabel[latestMoodPoint?.mood_label] || "N/A"}
            </p>
          </div>
        </div>
        <div className="mt-4 h-52">
          <Line
            data={data}
            options={{
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { display: false } },
              scales: {
                y: { min: 0, max: 1, ticks: { stepSize: 0.2 } },
              },
            }}
          />
        </div>
      </div>
    </section>
  );
}
