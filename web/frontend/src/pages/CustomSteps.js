import React from 'react';
import styled from 'styled-components';

const PURPLE = '#8e6fd7';
const PURPLE_LIGHT = '#e0d7fa';
const PURPLE_DARK = '#6c4bb6';
const GRAY = '#bdbdbd';

const StepsWrapper = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 0 auto 36px auto;
  max-width: 1200px;
  width: 100%;
  min-width: 900px;
  background: #fff;
`;

const StepItem = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1 1 0;
  min-width: 0;
  text-align: center;
  cursor: ${({ clickable }) => (clickable ? 'pointer' : 'default')};
`;

const StepCircle = styled.div.withConfig({
  shouldForwardProp: (prop) => prop !== 'active' && prop !== 'finished'
})`
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border: 2.5px solid ${({ active, finished }) =>
    active || finished ? PURPLE : PURPLE_LIGHT};
  background: ${({ active }) => (active ? PURPLE : '#fff')};
  color: ${({ active, finished }) =>
    active ? '#fff' : finished ? PURPLE : GRAY};
  font-size: 22px;
  font-weight: bold;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: ${({ active }) =>
    active ? '0 4px 16px #8e6fd744' : '0 2px 8px #e0e7ff44'};
  transition: all 0.2s;
  position: relative;
`;

const StepTitle = styled.div.withConfig({
  shouldForwardProp: (prop) => prop !== 'active' && prop !== 'finished'
})`
  font-size: 22px;
  font-weight: 700;
  color: ${({ active, finished }) =>
    active ? '#8e6fd7' : finished ? '#8e6fd7' : '#bdbdbd'};
  margin-top: 12px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`;

const ArrowSvg = styled.svg`
  width: 48px;
  height: 16px;
  margin: 0 8px;
  flex-shrink: 0;
`;

const CheckIcon = () => (
  <svg width="22" height="22" viewBox="0 0 22 22" fill="none">
    <circle cx="11" cy="11" r="11" fill="none" />
    <path d="M6 12.5L10 16L16 7.5" stroke="#8e6fd7" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const CustomSteps = ({ steps, current, onChange }) => (
  <StepsWrapper>
    {steps.map((item, idx) => (
      <React.Fragment key={item.title}>
        <StepItem
          clickable={!!onChange}
          onClick={() => onChange && onChange(idx)}
        >
          <StepCircle
            active={current === idx}
            finished={current > idx}
          >
            {current > idx ? <CheckIcon /> : idx + 1}
          </StepCircle>
          <StepTitle
            active={current === idx}
            finished={current > idx}
          >
            {item.title}
          </StepTitle>
        </StepItem>
        {idx < steps.length - 1 && (
          <ArrowSvg viewBox="0 0 48 16">
            <line x1="0" y1="8" x2="40" y2="8" stroke={current > idx ? PURPLE : PURPLE_LIGHT} strokeWidth="3" />
            <polygon points="40,4 48,8 40,12" fill={current > idx ? PURPLE : PURPLE_LIGHT} />
          </ArrowSvg>
        )}
      </React.Fragment>
    ))}
  </StepsWrapper>
);

export default CustomSteps; 