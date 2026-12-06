#!/usr/bin/env node

/**
 * 知识图谱生成器依赖安装脚本
 * 
 * 该脚本负责安装Puppeteer等必要依赖
 */

const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

console.log('🚀 开始安装知识图谱生成器依赖...');

// 检查package.json是否存在
const packageJsonPath = path.join(__dirname, 'package.json');

if (!fs.existsSync(packageJsonPath)) {
    console.log('📦 创建package.json文件...');
    
    const packageJson = {
        "name": "knowledge-graph-generator",
        "version": "1.0.0", 
        "description": "Knowledge Graph Image Generator using D3.js and Puppeteer",
        "main": "index.js",
        "scripts": {
            "test": "echo \"Error: no test specified\" && exit 1"
        },
        "keywords": ["knowledge-graph", "d3js", "puppeteer", "visualization"],
        "author": "yanguangshun",
        "license": "MIT",
        "dependencies": {
            "puppeteer": "^21.0.0"
        }
    };
    
    fs.writeFileSync(packageJsonPath, JSON.stringify(packageJson, null, 2));
    console.log('✅ package.json文件创建成功');
}

try {
    console.log('📥 安装Puppeteer依赖...');
    
    // 设置npm配置以提高安装成功率
    const npmConfig = [
        'npm config set puppeteer_download_host https://npm.taobao.org/mirrors',
        'npm config set puppeteer_download_path ./puppeteer',
        'npm install --no-audit --no-fund --production'
    ];
    
    for (const cmd of npmConfig) {
        console.log(`🔧 执行: ${cmd}`);
        try {
            execSync(cmd, { 
                cwd: __dirname, 
                stdio: 'inherit',
                timeout: 120000  // 2分钟超时
            });
        } catch (error) {
            console.warn(`⚠️  命令执行警告: ${cmd}`);
            console.warn(error.message);
        }
    }
    
    console.log('✅ 依赖安装完成!');
    
    // 验证安装
    try {
        require('puppeteer');
        console.log('🎉 Puppeteer验证成功!');
    } catch (error) {
        console.error('❌ Puppeteer验证失败:', error.message);
        process.exit(1);
    }
    
} catch (error) {
    console.error('❌ 安装过程中发生错误:', error.message);
    console.error('💡 建议手动执行: npm install puppeteer');
    process.exit(1);
}

console.log('🎊 知识图谱生成器依赖安装完成!');
console.log('');
console.log('📋 安装清单:');
console.log('  ✓ Puppeteer (浏览器自动化)');
console.log('  ✓ Chromium (内置浏览器)');
console.log('');
console.log('🚀 现在可以开始生成专业的知识图谱图片了!');
