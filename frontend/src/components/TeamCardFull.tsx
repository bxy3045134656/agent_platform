import React from 'react';

interface TeamCardFullProps {
  icon: string;
  name: string;
  agents: number;
  gradient: string;
  active?: boolean;
}

const TeamCardFull: React.FC<TeamCardFullProps> = ({ icon, name, agents, gradient, active }) => {
  return (
    <div className={`bg-bg-card border rounded-xl p-4 cursor-pointer transition-all hover:border-accent-blue hover:shadow-lg hover:shadow-accent-blue/10 ${active ? 'border-accent-blue/50' : 'border-border'}`}>
      <div className="flex items-center gap-3 mb-3">
        <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${gradient} flex items-center justify-center text-xl`}>{icon}</div>
        <div>
          <div className="text-sm font-semibold">{name}</div>
          <div className="text-xs text-text-muted">{agents} agents · 活跃中</div>
        </div>
      </div>
      <div className="flex items-center justify-between pt-3 border-t border-border">
        <div className="flex -space-x-2">
          {[...Array(Math.min(agents, 4))].map((_, i) => (
            <div key={i} className="w-6 h-6 rounded-full bg-bg-primary border border-border flex items-center justify-center text-xs">
              {['👨‍', '✍️', '', '⚛️'][i]}
            </div>
          ))}
        </div>
        <button className="text-xs text-accent-blue hover:underline">查看详情</button>
      </div>
    </div>
  );
};

export default TeamCardFull;