import { BarChart3 } from "lucide-react";
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from "recharts";

export default function NdrChart({ data }) {
  return <div className="panel chart-panel">
    <div className="panel-heading"><div><h3>NDR reason overview</h3><p>Breakdown of available failed delivery records</p></div><span className="panel-icon"><BarChart3 size={19} /></span></div>
    {data.length ? <div className="chart-layout"><div className="chart-wrap"><ResponsiveContainer width="100%" height={220}><PieChart><Pie data={data} dataKey="value" nameKey="name" innerRadius={62} outerRadius={88} paddingAngle={3}>{data.map((entry,index)=><Cell key={entry.name} fill={["#087b58","#42a889","#9ad6bf","#c7e8db","#d9a441"][index%5]} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer></div><div className="chart-legend">{data.slice(0,5).map((item,index)=><div className="legend-item" key={item.name}><span className={`legend-dot legend-${index}`} /><span>{item.name.replaceAll("_"," ")}</span><strong>{item.value}</strong></div>)}</div></div> : <div className="empty-state"><div className="empty-icon"><BarChart3 size={27}/></div><h3>No shipment data yet</h3><p>Shipment reason analytics will appear when NDR records are available.</p></div>}
  </div>;
}
