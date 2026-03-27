import React from 'react';

interface TeamCardProps {
  icon: string;
  name: string;
  agents: number;
  gradient: string;
  active?: boolean;
}

const TeamCard: React.FC<TeamCardProps> = ({ icon, name, agents, gradient, active }) => {
  return (
    <div className={`bg-bg-card border rounded-lg p-2.5 mb-1.5 cursor-pointer transition-all hover:border-accent-blue hover:shadow-lg hover:shadow-accent-blue/10 ${active ? 'border-accent-blue/50' : 'border-border'}`}>
      <div className="flex items-center gap-2">
        <div className={`w-6 h-6 rounded-lg bg-gradient-to-br ${gradient} flex items-center justify-center text-xs`}>{icon}</div>
        <div>
          <div className="text-xs font-semibold">{name}</div>
          <div className="text-[10px] text-text-muted">{agents} agents</div>
        </div>
      </div>
    </div>
  );
};

export default TeamCard;